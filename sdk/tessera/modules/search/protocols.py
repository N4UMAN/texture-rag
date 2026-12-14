"""The search seam."""

from __future__ import annotations

from typing import Protocol

from PIL import Image

from tessera.modules.search.schemas import SearchRequest, SearchResult


class Searcher(Protocol):
    """Finds the materials closest to a photo, a text query, or both."""

    def search(
        self, request: SearchRequest, image: Image.Image | None = None
    ) -> SearchResult:
        """Run one search.

        Args:
            request: Text, crop, top-k and filters.
            image: The query photo, or ``None`` for a text-only search.

        Returns:
            At most ``request.top_k`` hits, best first, one per material.

        Raises:
            InvalidInputError: If neither ``image`` nor ``request.text`` is
                given, or the crop falls outside the image.
        """
        ...
