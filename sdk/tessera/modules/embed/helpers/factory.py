"""Pick an embedder implementation from a registry key in settings."""

from __future__ import annotations

from tessera.core.config import Settings
from tessera.core.errors import UnknownModelError
from tessera.core.model_registry import get_model
from tessera.modules.embed.protocols import Embedder, TextEmbedder
from tessera.modules.embed.services.semantic import Siglip2Embedder
from tessera.modules.embed.services.visual import DinoV2Embedder


def build_visual_embedder(settings: Settings) -> Embedder:
    """Return the image embedder ``settings.visual_encoder`` names.

    Raises:
        UnknownModelError: If the key is not registered or has no image embedder.
    """
    spec = get_model(settings.visual_encoder)
    model_dir = settings.models_dir / spec.key
    if spec.key.startswith("dinov2"):
        return DinoV2Embedder(model_dir, encoder=spec.key)
    if spec.key.startswith("siglip2"):
        return Siglip2Embedder(model_dir, encoder=spec.key)
    raise UnknownModelError(f"no image embedder for {spec.key!r}")


def build_text_embedder(settings: Settings) -> TextEmbedder:
    """Return the text embedder ``settings.text_encoder`` names.

    Raises:
        UnknownModelError: If the key is not registered or has no text embedder.
    """
    spec = get_model(settings.text_encoder)
    if spec.key.startswith("siglip2"):
        return Siglip2Embedder(settings.models_dir / spec.key, encoder=spec.key)
    raise UnknownModelError(f"no text embedder for {spec.key!r}")
