"""Search request and result shapes."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from tessera.modules.catalog.schemas import Crop


class SearchRequest(BaseModel):
    """What to search for. The image itself travels beside this, not inside it.

    At least one of an image (passed to ``Searcher.search``) or ``text`` must be
    given.
    """

    model_config = ConfigDict(frozen=True)

    text: str | None = Field(default=None, max_length=500)
    crop: Crop | None = None
    top_k: int = Field(default=5, ge=1, le=100)
    categories: list[str] = Field(default_factory=list)


class SearchHit(BaseModel):
    """One material in the results."""

    model_config = ConfigDict(frozen=True)

    material_id: str
    name: str
    score: float
    preview_id: str


class SearchResult(BaseModel):
    """Results, best first, at most one hit per material."""

    model_config = ConfigDict(frozen=True)

    hits: list[SearchHit]
    encoders: list[str]
