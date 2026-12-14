"""Wire the configured ``Searcher`` from settings."""

from __future__ import annotations

from tessera.core.config import Settings
from tessera.modules.catalog.protocols import CatalogStore
from tessera.modules.embed.helpers.factory import build_visual_embedder
from tessera.modules.index.services.exact import NumpyExactIndex
from tessera.modules.search.protocols import Searcher
from tessera.modules.search.services.query import HybridSearcher


def build_searcher(settings: Settings, store: CatalogStore) -> Searcher:
    """Return the searcher settings describe, over ``store``.

    The text embedder joins in phase 3; until then text search is ``None``.
    Raises ``NotImplementedError`` while the parts it needs are still stubs.
    """
    return HybridSearcher(
        store=store,
        visual=build_visual_embedder(settings),
        text=None,
        index_factory=NumpyExactIndex,
    )
