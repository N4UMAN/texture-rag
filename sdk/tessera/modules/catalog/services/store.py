"""``SqliteCatalogStore``: the catalog in one SQLite file, raw SQL only."""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Self

import numpy as np
from numpy.typing import NDArray

from tessera.core.errors import ConflictError, InvalidInputError, NotFoundError
from tessera.modules.catalog.helpers.migrate import apply_migrations
from tessera.modules.catalog.schemas import (
    CatalogCounts,
    Embedding,
    MapKind,
    Material,
    Preview,
    PreviewKind,
    Tag,
    TagOrigin,
    TextureMap,
)

# Vectors on disk: float32, little-endian, whatever the host's byte order.
_VECTOR_DTYPE = np.dtype("<f4")

_TABLES = ("materials", "texture_maps", "previews", "embeddings", "tags", "generations")


class SqliteCatalogStore:
    """A ``CatalogStore`` backed by one SQLite file.

    Opening applies any pending migrations. Every connection runs with
    ``PRAGMA foreign_keys = ON``, because SQLite ships with it off and the
    ``ON DELETE CASCADE`` clauses would silently do nothing.

    One connection is shared and guarded by a lock, so the store can be used
    from FastAPI's threadpool. SQLite allows one writer at a time anyway.

    Args:
        path: The catalog file. Its folder is created if missing. ``":memory:"``
            gives a throwaway catalog.
    """

    def __init__(self, path: Path | str) -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(
            str(path), isolation_level=None, check_same_thread=False
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self.schema_version = apply_migrations(self._conn)

    def __enter__(self) -> Self:
        """Return the store, so it can be used in a ``with`` block."""
        return self

    def __exit__(self, *exc: object) -> None:
        """Close the store."""
        self.close()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            self._conn.execute("BEGIN")
            try:
                yield self._conn
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            self._conn.execute("COMMIT")

    def _read(self, sql: str, params: Sequence[object] = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    # -- writes --------------------------------------------------------------

    def add_material(
        self,
        material: Material,
        maps: Sequence[TextureMap] = (),
        previews: Sequence[Preview] = (),
        tags: Sequence[Tag] = (),
    ) -> None:
        """Write a material and its parts in one transaction.

        Raises:
            ConflictError: If ``(source, source_id)`` or an id already exists.
            InvalidInputError: If a part's ``material_id`` is not ``material.id``.
        """
        parts: list[TextureMap | Preview | Tag] = [*maps, *previews, *tags]
        for part in parts:
            if part.material_id != material.id:
                raise InvalidInputError(
                    f"{type(part).__name__} belongs to {part.material_id}, "
                    f"not {material.id}"
                )
        try:
            with self._tx() as conn:
                conn.execute(
                    "INSERT INTO materials (id, name, source, source_id, license,"
                    " category, is_generated, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        material.id,
                        material.name,
                        material.source,
                        material.source_id,
                        material.license,
                        material.category,
                        int(material.is_generated),
                        material.created_at,
                    ),
                )
                conn.executemany(
                    "INSERT INTO texture_maps (id, material_id, kind, path, width,"
                    " height) VALUES (?, ?, ?, ?, ?, ?)",
                    [
                        (m.id, m.material_id, m.kind.value, m.path, m.width, m.height)
                        for m in maps
                    ],
                )
                conn.executemany(
                    "INSERT INTO previews (id, material_id, kind, path,"
                    " render_settings) VALUES (?, ?, ?, ?, ?)",
                    [
                        (
                            p.id,
                            p.material_id,
                            p.kind.value,
                            p.path,
                            None
                            if p.render_settings is None
                            else json.dumps(p.render_settings),
                        )
                        for p in previews
                    ],
                )
                conn.executemany(
                    "INSERT INTO tags (material_id, tag, origin) VALUES (?, ?, ?)",
                    [(t.material_id, t.tag, t.origin.value) for t in tags],
                )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"cannot add material {material.id}: {exc}") from exc

    def put_embedding(
        self, preview_id: str, encoder: str, vector: NDArray[np.float32]
    ) -> Embedding:
        """Store one vector for one preview under one encoder.

        Raises:
            NotFoundError: If the preview does not exist.
            ConflictError: If this preview already has a vector for ``encoder``.
            InvalidInputError: If ``vector`` is not 1-D and non-empty.
        """
        array = np.asarray(vector, dtype=_VECTOR_DTYPE)
        if array.ndim != 1 or array.size == 0:
            raise InvalidInputError(f"vector must be 1-D and non-empty: {array.shape}")
        record = Embedding(
            preview_id=preview_id,
            encoder=encoder,
            dim=int(array.size),
            vector=array.tobytes(),
        )
        try:
            with self._tx() as conn:
                exists = conn.execute(
                    "SELECT 1 FROM previews WHERE id = ?", (preview_id,)
                ).fetchone()
                if exists is None:
                    raise NotFoundError(f"no preview {preview_id}")
                conn.execute(
                    "INSERT INTO embeddings (id, preview_id, encoder, dim, vector)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (record.id, preview_id, encoder, record.dim, record.vector),
                )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(
                f"preview {preview_id} already has a vector for {encoder!r}"
            ) from exc
        return record

    # -- reads ---------------------------------------------------------------

    def get_material(self, material_id: str) -> Material:
        """Return one material.

        Raises:
            NotFoundError: If no material has this id.
        """
        rows = self._read("SELECT * FROM materials WHERE id = ?", (material_id,))
        if not rows:
            raise NotFoundError(f"no material {material_id}")
        row = rows[0]
        return Material(
            id=row["id"],
            name=row["name"],
            source=row["source"],
            source_id=row["source_id"],
            license=row["license"],
            category=row["category"],
            is_generated=bool(row["is_generated"]),
            created_at=row["created_at"],
        )

    def maps_for(self, material_id: str) -> list[TextureMap]:
        """Return a material's texture maps, empty if none."""
        rows = self._read(
            "SELECT * FROM texture_maps WHERE material_id = ? ORDER BY kind, id",
            (material_id,),
        )
        return [
            TextureMap(
                id=r["id"],
                material_id=r["material_id"],
                kind=MapKind(r["kind"]),
                path=r["path"],
                width=r["width"],
                height=r["height"],
            )
            for r in rows
        ]

    def previews_for(self, material_id: str) -> list[Preview]:
        """Return a material's previews, empty if none."""
        rows = self._read(
            "SELECT * FROM previews WHERE material_id = ? ORDER BY id", (material_id,)
        )
        return [_preview(r) for r in rows]

    def tags_for(self, material_id: str) -> list[Tag]:
        """Return a material's tags, empty if none."""
        rows = self._read(
            "SELECT * FROM tags WHERE material_id = ? ORDER BY tag", (material_id,)
        )
        return [
            Tag(
                material_id=r["material_id"],
                tag=r["tag"],
                origin=TagOrigin(r["origin"]),
            )
            for r in rows
        ]

    def previews_missing_embedding(self, encoder: str) -> list[Preview]:
        """Return every preview with no vector for ``encoder`` yet."""
        rows = self._read(
            "SELECT p.* FROM previews p WHERE NOT EXISTS ("
            " SELECT 1 FROM embeddings e WHERE e.preview_id = p.id AND e.encoder = ?)"
            " ORDER BY p.id",
            (encoder,),
        )
        return [_preview(r) for r in rows]

    def load_vectors(self, encoder: str) -> tuple[list[str], NDArray[np.float32]]:
        """Load every vector for one encoder as one ``(n, dim)`` float32 matrix.

        Raises:
            ConflictError: If stored vectors for ``encoder`` disagree on ``dim``.
        """
        rows = self._read(
            "SELECT preview_id, dim, vector FROM embeddings WHERE encoder = ?"
            " ORDER BY preview_id",
            (encoder,),
        )
        if not rows:
            return [], np.empty((0, 0), dtype=np.float32)
        dims = {int(r["dim"]) for r in rows}
        if len(dims) != 1:
            raise ConflictError(f"vectors for {encoder!r} have mixed dims: {dims}")
        ids = [str(r["preview_id"]) for r in rows]
        blob = b"".join(r["vector"] for r in rows)
        matrix = np.frombuffer(blob, dtype=_VECTOR_DTYPE).reshape(len(rows), dims.pop())
        return ids, matrix.astype(np.float32)

    def counts(self) -> CatalogCounts:
        """Return row counts per table and embeddings per encoder."""
        totals = {
            table: int(self._read(f"SELECT COUNT(*) FROM {table}")[0][0])
            for table in _TABLES
        }
        by_encoder = {
            str(r["encoder"]): int(r["n"])
            for r in self._read(
                "SELECT encoder, COUNT(*) AS n FROM embeddings GROUP BY encoder"
                " ORDER BY encoder"
            )
        }
        return CatalogCounts(**totals, embeddings_by_encoder=by_encoder)

    def close(self) -> None:
        """Close the connection. Safe to call twice."""
        with self._lock:
            self._conn.close()


def _preview(row: sqlite3.Row) -> Preview:
    settings = row["render_settings"]
    return Preview(
        id=row["id"],
        material_id=row["material_id"],
        kind=PreviewKind(row["kind"]),
        path=row["path"],
        render_settings=None if settings is None else json.loads(settings),
    )
