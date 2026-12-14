"""The catalog seam. ``SqliteCatalogStore`` is today's only implementation."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from tessera.modules.catalog.schemas import (
    CatalogCounts,
    Embedding,
    Material,
    Preview,
    Tag,
    TextureMap,
)


class CatalogStore(Protocol):
    """Persistent storage for materials and their vectors."""

    def add_material(
        self,
        material: Material,
        maps: Sequence[TextureMap] = (),
        previews: Sequence[Preview] = (),
        tags: Sequence[Tag] = (),
    ) -> None:
        """Write a material and its parts in one transaction: all or nothing.

        Raises:
            ConflictError: If ``(source, source_id)`` or an id already exists.
            InvalidInputError: If a part's ``material_id`` is not ``material.id``.
        """
        ...

    def get_material(self, material_id: str) -> Material:
        """Return one material.

        Raises:
            NotFoundError: If no material has this id.
        """
        ...

    def maps_for(self, material_id: str) -> list[TextureMap]:
        """Return a material's texture maps, empty if none."""
        ...

    def previews_for(self, material_id: str) -> list[Preview]:
        """Return a material's previews, empty if none."""
        ...

    def tags_for(self, material_id: str) -> list[Tag]:
        """Return a material's tags, empty if none."""
        ...

    def put_embedding(
        self, preview_id: str, encoder: str, vector: NDArray[np.float32]
    ) -> Embedding:
        """Store one vector for one preview under one encoder.

        Args:
            preview_id: The preview the vector was computed from.
            encoder: Registry key of the encoder that produced it.
            vector: A 1-D float array. Stored as float32 little-endian.

        Returns:
            The stored record.

        Raises:
            NotFoundError: If the preview does not exist.
            ConflictError: If this preview already has a vector for ``encoder``.
            InvalidInputError: If ``vector`` is not 1-D and non-empty.
        """
        ...

    def previews_missing_embedding(self, encoder: str) -> list[Preview]:
        """Return every preview with no vector for ``encoder`` yet."""
        ...

    def load_vectors(self, encoder: str) -> tuple[list[str], NDArray[np.float32]]:
        """Load every vector for one encoder as a single matrix.

        Returns:
            ``(preview_ids, matrix)`` where row ``i`` of ``matrix`` (shape
            ``(n, dim)``, float32) belongs to ``preview_ids[i]``. With no
            vectors, ``([], array of shape (0, 0))``.

        Raises:
            ConflictError: If stored vectors for ``encoder`` disagree on ``dim``.
        """
        ...

    def counts(self) -> CatalogCounts:
        """Return row counts per table and embeddings per encoder."""
        ...

    def close(self) -> None:
        """Release the underlying connection. Safe to call twice."""
        ...
