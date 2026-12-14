from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tessera.core.config import Settings
from tessera.modules.catalog.schemas import (
    MapKind,
    Material,
    Preview,
    PreviewKind,
    TextureMap,
)
from tessera.modules.catalog.services.store import SqliteCatalogStore


def make_settings(tmp: Path, **overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "data_dir": tmp / "data",
        "models_dir": tmp / "models",
    }
    base.update(overrides)
    # **Never the developer's `.env`.** A test that read it would point at real
    # weights and a real catalog.
    return Settings(_env_file=None, **base)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return make_settings(tmp_path)


@pytest.fixture
def store(settings: Settings) -> Iterator[SqliteCatalogStore]:
    with SqliteCatalogStore(settings.catalog_file) as s:
        yield s


def material_with_parts(
    source_id: str = "Bricks076C",
) -> tuple[Material, list[TextureMap], list[Preview]]:
    material = Material(
        name=source_id,
        source="ambientcg",
        source_id=source_id,
        license="CC0-1.0",
        category="bricks",
    )
    maps = [
        TextureMap(material_id=material.id, kind=MapKind.ALBEDO, path="a.jpg"),
        TextureMap(material_id=material.id, kind=MapKind.NORMAL, path="n.jpg"),
    ]
    previews = [
        Preview(
            material_id=material.id,
            kind=PreviewKind.SPHERE,
            path="p.png",
            render_settings={"hdri": "studio", "samples": 64},
        )
    ]
    return material, maps, previews
