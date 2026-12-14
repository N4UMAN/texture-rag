"""``DinoV2Embedder``: visual similarity with DINOv2. Owner writes this."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image


class DinoV2Embedder:
    """An ``Embedder`` backed by DINOv2 (``dinov2-s`` in the model registry).

    Contract:

    * Loads weights from ``model_dir`` only, never the network (offline-first;
      ``scripts/fetch_weights.py`` puts them there). A missing folder raises
      ``FileNotFoundError`` naming the folder and the fetch command.
    * ``encoder`` is the registry key; ``dim`` matches the registry entry
      (384 for DINOv2-S) and is checked against the loaded config.
    * ``embed_images`` returns float32 rows of shape ``(n, dim)``, each L2
      unit-norm. Same image in, same vector out (eval mode, no dropout).
    * Runs on CPU by default; ``device`` is passed through to torch.
    * Pooling choice (CLS token, mean of patch tokens, or both) is the
      implementer's, recorded in ``docs/decisions.md``.

    Args:
        model_dir: Folder with ``config.json`` and ``model.safetensors``.
        encoder: Registry key to report. Defaults to ``"dinov2-s"``.
        device: Torch device string.
    """

    def __init__(
        self, model_dir: Path, encoder: str = "dinov2-s", device: str = "cpu"
    ) -> None:
        raise NotImplementedError("embed.services.visual.DinoV2Embedder")

    @property
    def encoder(self) -> str:
        """The registry key for these vectors."""
        raise NotImplementedError("embed.services.visual.DinoV2Embedder")

    @property
    def dim(self) -> int:
        """Vector length, from the registry."""
        raise NotImplementedError("embed.services.visual.DinoV2Embedder")

    def embed_images(self, images: Sequence[Image.Image]) -> NDArray[np.float32]:
        """Embed a batch of images into unit-norm rows of shape ``(n, dim)``."""
        raise NotImplementedError("embed.services.visual.DinoV2Embedder")
