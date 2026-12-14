"""What a ``LibraryReader`` yields."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from tessera.modules.catalog.schemas import Material, Preview, Tag, TextureMap


class MaterialBundle(BaseModel):
    """One material and its parts, as read from a library folder.

    Invariant: every map, preview and tag has ``material_id == material.id``.
    ``CatalogStore.add_material`` refuses a bundle that breaks it.
    """

    model_config = ConfigDict(frozen=True)

    material: Material
    maps: list[TextureMap] = Field(default_factory=list)
    previews: list[Preview] = Field(default_factory=list)
    tags: list[Tag] = Field(default_factory=list)
