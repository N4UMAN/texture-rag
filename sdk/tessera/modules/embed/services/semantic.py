"""``Siglip2Embedder``: text and image in one space. Owner writes this."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image


class Siglip2Embedder:
    """Both an ``Embedder`` and a ``TextEmbedder``, backed by SigLIP 2.

    Registry key ``siglip2`` (``google/siglip2-base-patch16-384``).

    Contract:

    * Loads weights and tokenizer from ``model_dir`` only, never the network.
    * Image and text vectors share one space: a text query's vector is
      compared directly against preview vectors embedded by this class.
    * Both methods return float32 rows of shape ``(n, dim)``, L2 unit-norm.
    * ``dim`` must match the registry entry. The registry's 768 is the
      transformers default for a base model, not read off the card: confirm it
      on the first forward pass and correct the registry if it differs.
    * Text is truncated to the model's context (64 tokens), padded to
      ``max_length`` as SigLIP was trained.

    Args:
        model_dir: Folder with ``config.json``, ``model.safetensors`` and the
            tokenizer files.
        encoder: Registry key to report.
        device: Torch device string.
    """

    def __init__(
        self, model_dir: Path, encoder: str = "siglip2", device: str = "cpu"
    ) -> None:
        raise NotImplementedError("embed.services.semantic.Siglip2Embedder")

    @property
    def encoder(self) -> str:
        """The registry key for these vectors."""
        raise NotImplementedError("embed.services.semantic.Siglip2Embedder")

    @property
    def dim(self) -> int:
        """Vector length, from the registry."""
        raise NotImplementedError("embed.services.semantic.Siglip2Embedder")

    def embed_images(self, images: Sequence[Image.Image]) -> NDArray[np.float32]:
        """Embed a batch of images into unit-norm rows of shape ``(n, dim)``."""
        raise NotImplementedError("embed.services.semantic.Siglip2Embedder")

    def embed_texts(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Embed a batch of text queries into unit-norm rows of shape ``(n, dim)``."""
        raise NotImplementedError("embed.services.semantic.Siglip2Embedder")
