from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from tessera.core.errors import MigrationError
from tessera.modules.catalog.helpers.migrate import (
    apply_migrations,
    current_version,
    load_migrations,
)
from tessera.modules.catalog.services.store import SqliteCatalogStore
from tests.conftest import material_with_parts

TABLES = {"materials", "texture_maps", "previews", "embeddings", "tags", "generations"}


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path, isolation_level=None)


def test_migrations_are_packaged_and_numbered_from_one() -> None:
    migrations = load_migrations()
    assert migrations, "no .sql files found: check the package data"
    assert [m.version for m in migrations] == list(range(1, len(migrations) + 1))


def test_fresh_catalog_reaches_the_latest_version(tmp_path: Path) -> None:
    latest = load_migrations()[-1].version
    with SqliteCatalogStore(tmp_path / "c.db") as store:
        assert store.schema_version == latest
    conn = _connect(tmp_path / "c.db")
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    assert current_version(conn) == latest
    assert names >= TABLES


def test_reopening_applies_nothing_twice(tmp_path: Path) -> None:
    SqliteCatalogStore(tmp_path / "c.db").close()
    conn = _connect(tmp_path / "c.db")
    version = current_version(conn)
    assert apply_migrations(conn) == version


def test_newer_catalog_than_package_is_refused(tmp_path: Path) -> None:
    conn = _connect(tmp_path / "c.db")
    conn.execute("PRAGMA user_version = 999")
    with pytest.raises(MigrationError):
        apply_migrations(conn)


def test_foreign_keys_are_on_and_cascade(store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    store.add_material(material, maps, previews)
    conn = store._conn
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    conn.execute("DELETE FROM materials WHERE id = ?", (material.id,))
    assert store.counts().texture_maps == 0
    assert store.counts().previews == 0


def test_bad_map_kind_is_refused_by_the_schema(store: SqliteCatalogStore) -> None:
    material, _, _ = material_with_parts()
    store.add_material(material)
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute(
            "INSERT INTO texture_maps (id, material_id, kind, path)"
            " VALUES ('x', ?, 'specular', 'p')",
            (material.id,),
        )
