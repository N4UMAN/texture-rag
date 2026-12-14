"""Evaluation inputs and the report written to ``docs/measurements/``."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from tessera.modules.catalog.schemas import Crop, utc_now


class EvalCase(BaseModel):
    """One labelled query: a real photo and the material that should come back."""

    model_config = ConfigDict(frozen=True)

    query_image: str
    expected_material_id: str
    crop: Crop | None = None
    note: str | None = None


class EvalMiss(BaseModel):
    """A case whose expected material was not in the top ``max(k_values)``."""

    model_config = ConfigDict(frozen=True)

    query_image: str
    expected_material_id: str
    returned_material_ids: list[str]


class EvalReport(BaseModel):
    """Recall at each k over one eval set, with the misses listed."""

    model_config = ConfigDict(frozen=True)

    n_cases: int
    recall_at: dict[int, float]
    misses: list[EvalMiss]
    config: dict[str, str] = Field(default_factory=dict)
    created_at: str = Field(default_factory=utc_now)
