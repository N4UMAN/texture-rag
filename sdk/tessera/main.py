"""The FastAPI test server. Needs the ``[server]`` extra.

``create_app`` takes its collaborators as arguments, so tests build the whole
server around a temporary catalog and fakes, with no weights.

Run it from ``sdk/``::

    uvicorn tessera.main:create_app --factory --port 8000
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from tessera import __version__
from tessera.core.config import Settings, get_settings
from tessera.core.errors import (
    ConflictError,
    InvalidInputError,
    NotFoundError,
    TesseraError,
    UnknownModelError,
)
from tessera.core.logging import configure_logging
from tessera.modules.catalog.protocols import CatalogStore
from tessera.modules.catalog.router import router as catalog_router
from tessera.modules.catalog.services.store import SqliteCatalogStore
from tessera.modules.health.router import router as health_router
from tessera.modules.search.helpers.build import build_searcher
from tessera.modules.search.protocols import Searcher
from tessera.modules.search.router import router as search_router

# Typed errors to HTTP status. Anything not listed is a 500.
_STATUS: dict[type[TesseraError], int] = {
    NotFoundError: 404,
    ConflictError: 409,
    InvalidInputError: 422,
    UnknownModelError: 500,
}


def create_app(
    settings: Settings | None = None,
    *,
    store: CatalogStore | None = None,
    searcher: Searcher | None = None,
) -> FastAPI:
    """Build the server.

    Args:
        settings: Configuration; read from the environment when ``None``.
        store: The catalog. When ``None``, a ``SqliteCatalogStore`` is opened
            at ``settings.catalog_file`` and closed on shutdown.
        searcher: The searcher. When ``None``, one is built from settings on
            first use, so the server starts even while search is a stub.

    Returns:
        The app, with the health, search and catalog routers mounted.
    """
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    owned_store = store is None
    the_store: CatalogStore = store or SqliteCatalogStore(cfg.catalog_file)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        if owned_store:
            the_store.close()

    app = FastAPI(title="tessera", version=__version__, lifespan=lifespan)
    app.state.settings = cfg
    app.state.store = the_store
    app.state.get_searcher = _searcher_getter(cfg, the_store, searcher)

    @app.exception_handler(TesseraError)
    async def _tessera_error(_request: Request, exc: TesseraError) -> JSONResponse:
        status = next(
            (code for kind, code in _STATUS.items() if isinstance(exc, kind)), 500
        )
        return JSONResponse(status_code=status, content={"detail": str(exc)})

    @app.exception_handler(NotImplementedError)
    async def _not_built(_request: Request, exc: NotImplementedError) -> JSONResponse:
        return JSONResponse(
            status_code=501, content={"detail": f"not built yet: {exc}"}
        )

    app.include_router(health_router)
    app.include_router(search_router)
    app.include_router(catalog_router)
    return app


def _searcher_getter(
    settings: Settings, store: CatalogStore, injected: Searcher | None
) -> Callable[[], Searcher]:
    cache: list[Searcher] = [injected] if injected is not None else []

    def get() -> Searcher:
        if not cache:
            cache.append(build_searcher(settings, store))
        return cache[0]

    return get
