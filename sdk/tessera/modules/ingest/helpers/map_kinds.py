"""Filename suffix to map kind, for libraries that name maps by suffix.

ambientCG names files ``<AssetId>_<Resolution>-<Format>_<Map>.<ext>``, e.g.
``Bricks076C_1K-JPG_NormalGL.jpg``. The map name is the last underscore-
separated part of the stem. Matching is case-insensitive.
"""

from __future__ import annotations

from pathlib import Path

from tessera.modules.catalog.schemas import MapKind

# Both normal conventions map to NORMAL. ambientCG ships both; which one to keep
# is the reader's call (GL is Blender's convention, DX is Unreal's). See
# normal_convention().
SUFFIXES: dict[str, MapKind] = {
    "color": MapKind.ALBEDO,
    "albedo": MapKind.ALBEDO,
    "basecolor": MapKind.ALBEDO,
    "diffuse": MapKind.ALBEDO,
    "normalgl": MapKind.NORMAL,
    "normaldx": MapKind.NORMAL,
    "normal": MapKind.NORMAL,
    "roughness": MapKind.ROUGHNESS,
    "displacement": MapKind.HEIGHT,
    "height": MapKind.HEIGHT,
    "ambientocclusion": MapKind.AO,
    "ao": MapKind.AO,
    "metalness": MapKind.METALNESS,
    "metallic": MapKind.METALNESS,
}

IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".tif", ".tiff", ".exr"})


def map_suffix(path: Path | str) -> str:
    """Return the lower-cased last ``_`` part of a file's stem.

    ``"Bricks076C_1K-JPG_NormalGL.jpg"`` gives ``"normalgl"``.
    """
    return Path(path).stem.rsplit("_", 1)[-1].lower()


def map_kind_for(path: Path | str) -> MapKind | None:
    """Return the map kind a file holds, or ``None`` if it is not a known map.

    Non-image files return ``None`` whatever their name.
    """
    if Path(path).suffix.lower() not in IMAGE_EXTENSIONS:
        return None
    return SUFFIXES.get(map_suffix(path))


def normal_convention(path: Path | str) -> str | None:
    """Return ``"gl"`` or ``"dx"`` for a normal map that says which, else ``None``."""
    suffix = map_suffix(path)
    if suffix == "normalgl":
        return "gl"
    if suffix == "normaldx":
        return "dx"
    return None
