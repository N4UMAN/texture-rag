from __future__ import annotations

import pytest

from tessera.modules.catalog.schemas import MapKind
from tessera.modules.ingest.helpers.map_kinds import map_kind_for, normal_convention


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Bricks076C_1K-JPG_Color.jpg", MapKind.ALBEDO),
        ("Bricks076C_1K-JPG_NormalGL.jpg", MapKind.NORMAL),
        ("Bricks076C_1K-JPG_NormalDX.jpg", MapKind.NORMAL),
        ("Bricks076C_1K-JPG_Roughness.jpg", MapKind.ROUGHNESS),
        ("Bricks076C_1K-JPG_Displacement.jpg", MapKind.HEIGHT),
        ("Bricks076C_1K-JPG_AmbientOcclusion.jpg", MapKind.AO),
        ("Metal012_2K-PNG_Metalness.PNG", MapKind.METALNESS),
    ],
)
def test_ambientcg_suffixes(name: str, kind: MapKind) -> None:
    assert map_kind_for(name) is kind


@pytest.mark.parametrize(
    "name",
    ["Bricks076C.png", "Bricks076C_1K-JPG_Color.usdc", "readme.txt", "x_Unknown.jpg"],
)
def test_non_maps_are_none(name: str) -> None:
    assert map_kind_for(name) is None


def test_normal_convention() -> None:
    assert normal_convention("a_NormalGL.jpg") == "gl"
    assert normal_convention("a_NormalDX.jpg") == "dx"
    assert normal_convention("a_Color.jpg") is None
