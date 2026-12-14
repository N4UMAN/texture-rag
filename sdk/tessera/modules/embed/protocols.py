"""The embedding seams: images to vectors, and text to vectors."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np
from numpy.typing import NDArray
from PIL import Image


class Embedder(Protocol):
    """Turns images into vectors that can be compared by cosine similarity."""

    @property
    def encoder(self) -> str:
        """The registry key stored in ``embeddings.encoder`` for these vectors."""
        ...

    @property
    def dim(self) -> int:
        """Length of every vector this embedder returns."""
        ...

    def embed_images(self, images: Sequence[Image.Image]) -> NDArray[np.float32]:
        """Embed a batch of images.

        Args:
            images: PIL images in any mode; implementations convert to RGB.

        Returns:
            Shape ``(len(images), dim)``, float32, each row unit-norm (L2 = 1),
            so a dot product is a cosine similarity. ``len(images) == 0`` gives
            shape ``(0, dim)``.
        """
        ...


class TextEmbedder(Protocol):
    """Turns text into vectors in the same space as an image embedder's."""

    @property
    def encoder(self) -> str:
        """The registry key stored in ``embeddings.encoder`` for these vectors."""
        ...

    @property
    def dim(self) -> int:
        """Length of every vector this embedder returns."""
        ...

    def embed_texts(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Embed a batch of text queries.

        Args:
            texts: Short queries, e.g. ``"wet mossy cobblestone"``.

        Returns:
            Shape ``(len(texts), dim)``, float32, unit-norm rows.
        """
        ...
