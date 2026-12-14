"""The six catalog records. Types only, no behaviour.

Field-for-field with ``helpers/migrations/0001_init.sql``; ``docs/data-model.md``
says why each exists. IDs are UUID4 strings; timestamps are ISO 8601 in UTC.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, JsonValue


def new_id() -> str:
    """Return a fresh UUID4 string, the id format of every record."""
    return str(uuid4())


def utc_now() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(UTC).isoformat()


class MapKind(StrEnum):
    """Which PBR channel a texture map holds."""

    ALBEDO = "albedo"
    NORMAL = "normal"
    ROUGHNESS = "roughness"
    HEIGHT = "height"
    AO = "ao"
    METALNESS = "metalness"


class PreviewKind(StrEnum):
    """How a preview image was made."""

    SPHERE = "sphere"
    FLAT = "flat"
    SWATCH = "swatch"


class TagOrigin(StrEnum):
    """Who attached a tag."""

    MANUAL = "manual"
    AUTO = "auto"


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True)


class Crop(_Record):
    """A pixel rectangle inside an image, origin top-left."""

    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class Material(_Record):
    """What a search returns: one material from one library."""

    id: str = Field(default_factory=new_id)
    name: str
    source: str
    source_id: str
    license: str
    category: str | None = None
    is_generated: bool = False
    created_at: str = Field(default_factory=utc_now)


class TextureMap(_Record):
    """One image file of a material, e.g. its normal map."""

    id: str = Field(default_factory=new_id)
    material_id: str
    kind: MapKind
    path: str
    width: int | None = None
    height: int | None = None


class Preview(_Record):
    """A rendered or shipped picture of a material. This is what gets embedded."""

    id: str = Field(default_factory=new_id)
    material_id: str
    kind: PreviewKind
    path: str
    render_settings: dict[str, JsonValue] | None = None


class Embedding(_Record):
    """One vector for one preview from one encoder.

    ``vector`` is float32 little-endian bytes of length ``dim * 4``.
    """

    id: str = Field(default_factory=new_id)
    preview_id: str
    encoder: str
    dim: int = Field(gt=0)
    vector: bytes


class Tag(_Record):
    """A keyword on a material, for filters and keyword search."""

    material_id: str
    tag: str
    origin: TagOrigin = TagOrigin.MANUAL


class Generation(_Record):
    """Provenance for a generated material."""

    id: str = Field(default_factory=new_id)
    query_image: str
    crop: Crop | None = None
    model: str
    params: dict[str, JsonValue] = Field(default_factory=dict)
    result_material_id: str | None = None
