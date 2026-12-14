"""``FakeEmbedder``: deterministic vectors with no model, for tests.

A vector is drawn from a random generator seeded with a SHA-256 of the input,
then unit-normalised. Identical inputs give identical vectors; different inputs
give different (and nearly orthogonal) ones. It says nothing about what an
image looks like: it exists so every test runs offline with no weights.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from PIL import Image


class FakeEmbedder:
    """Implements both ``Embedder`` and ``TextEmbedder``.

    Args:
        dim: Vector length. Defaults to 384, DINOv2-S's size.
    """

    def __init__(self, dim: int = 384) -> None:
        if dim <= 0:
            raise ValueError(f"dim must be positive, got {dim}")
        self._dim = dim

    @property
    def encoder(self) -> str:
        """``"fake-<dim>"``, so fake vectors never mix with real ones."""
        return f"fake-{self._dim}"

    @property
    def dim(self) -> int:
        """Length of every vector."""
        return self._dim

    def embed_images(self, images: Sequence[Image.Image]) -> NDArray[np.float32]:
        """Hash each image's mode, size and pixels into a unit vector."""
        return self._stack(
            [
                f"{img.mode}:{img.size}".encode() + b"\x00" + img.tobytes()
                for img in images
            ]
        )

    def embed_texts(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Hash each string's UTF-8 bytes into a unit vector."""
        return self._stack([b"text\x00" + t.encode("utf-8") for t in texts])

    def _stack(self, payloads: list[bytes]) -> NDArray[np.float32]:
        out = np.empty((len(payloads), self._dim), dtype=np.float32)
        for i, payload in enumerate(payloads):
            seed = int.from_bytes(hashlib.sha256(payload).digest()[:8], "little")
            vector = np.random.default_rng(seed).standard_normal(self._dim)
            out[i] = vector / np.linalg.norm(vector)
        return out
