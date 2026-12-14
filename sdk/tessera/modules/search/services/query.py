"""``HybridSearcher``: visual + text + colour, fused. Owner writes this."""

from __future__ import annotations

from collections.abc import Callable

from PIL import Image

from tessera.modules.catalog.protocols import CatalogStore
from tessera.modules.embed.protocols import Embedder, TextEmbedder
from tessera.modules.index.protocols import VectorIndex
from tessera.modules.search.schemas import SearchRequest, SearchResult


class HybridSearcher:
    """A ``Searcher`` that combines several signals.

    Phase 1 uses the visual embedder alone; phase 3 adds the text embedder,
    score fusion (``helpers/fusion.py``) and the colour rerank
    (``utils/colour.py``), **each measured on its own** before the next.

    Contract:

    * Image query: crop if ``request.crop`` is set, embed with ``visual``,
      search the index built from ``store.load_vectors(visual.encoder)``.
    * Text query: embed with ``text``; search vectors of ``text.encoder``.
    * Hits are previews; map each to its material and keep the best-scoring
      preview per material (dedupe), then cut to ``request.top_k``.
    * ``categories``, when non-empty, filters materials by ``category``.
    * Deterministic: the same catalog and query give the same result.

    Args:
        store: The catalog.
        visual: Image embedder for photo queries.
        text: Text embedder for text queries; ``None`` until phase 3.
        index_factory: Makes a fresh empty ``VectorIndex`` per encoder.
    """

    def __init__(
        self,
        store: CatalogStore,
        visual: Embedder,
        text: TextEmbedder | None,
        index_factory: Callable[[], VectorIndex],
    ) -> None:
        raise NotImplementedError("search.services.query.HybridSearcher")

    def search(
        self, request: SearchRequest, image: Image.Image | None = None
    ) -> SearchResult:
        """Run one search. See ``Searcher.search``."""
        raise NotImplementedError("search.services.query.HybridSearcher")
