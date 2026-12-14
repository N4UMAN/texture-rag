"""Read-side shapes the catalog returns: a material with its parts, and counts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from tessera.modules.catalog.schemas.records import Material, Preview, Tag, TextureMap


class MaterialDetail(BaseModel):
    """A material together with everything that hangs off it."""

    model_config = ConfigDict(frozen=True)

    material: Material
    maps: list[TextureMap]
    previews: list[Preview]
    tags: list[Tag]


class CatalogCounts(BaseModel):
    """Row counts per table, and embeddings per encoder."""

    model_config = ConfigDict(frozen=True)

    materials: int
    texture_maps: int
    previews: int
    embeddings: int
    tags: int
    generations: int
    embeddings_by_encoder: dict[str, int]
