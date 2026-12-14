"""``GET /health``."""

from __future__ import annotations

from fastapi import APIRouter, Request

from tessera import __version__
from tessera.modules.health.schemas import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus)
def health(request: Request) -> HealthStatus:
    """Return ``ok`` with the package version and catalog schema version."""
    return HealthStatus(
        status="ok",
        version=__version__,
        schema_version=request.app.state.store.schema_version,
    )
