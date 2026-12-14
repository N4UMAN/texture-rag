"""``GET /materials/{material_id}``."""

from __future__ import annotations

from fastapi import APIRouter, Request

from tessera.modules.catalog.protocols import CatalogStore
from tessera.modules.catalog.schemas import MaterialDetail

router = APIRouter(tags=["catalog"])


@router.get("/materials/{material_id}", response_model=MaterialDetail)
def get_material(material_id: str, request: Request) -> MaterialDetail:
    """Return one material with its maps, previews and tags. 404 if unknown."""
    store: CatalogStore = request.app.state.store
    return MaterialDetail(
        material=store.get_material(material_id),
        maps=store.maps_for(material_id),
        previews=store.previews_for(material_id),
        tags=store.tags_for(material_id),
    )
