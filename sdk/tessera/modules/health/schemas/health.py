"""The health check response."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class HealthStatus(BaseModel):
    """Liveness and the catalog's schema version."""

    status: Literal["ok"]
    version: str
    schema_version: int
