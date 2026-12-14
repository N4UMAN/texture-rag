from __future__ import annotations

import numpy as np
from PIL import Image

from tessera.modules.embed.protocols import Embedder, TextEmbedder
from tessera.modules.embed.services.fake import FakeEmbedder


def _image(colour: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", (8, 8), colour)


def test_satisfies_both_protocols() -> None:
    fake = FakeEmbedder(16)
    image_side: Embedder = fake
    text_side: TextEmbedder = fake
    assert image_side.dim == text_side.dim == 16
    assert fake.encoder == "fake-16"


def test_same_input_same_vector() -> None:
    a = FakeEmbedder(32).embed_images([_image((10, 20, 30))])
    b = FakeEmbedder(32).embed_images([_image((10, 20, 30))])
    np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(
        FakeEmbedder(32).embed_texts(["moss"]), FakeEmbedder(32).embed_texts(["moss"])
    )


def test_different_input_different_vector() -> None:
    vectors = FakeEmbedder(32).embed_images([_image((0, 0, 0)), _image((0, 0, 1))])
    assert not np.allclose(vectors[0], vectors[1])
    texts = FakeEmbedder(32).embed_texts(["moss", "rust"])
    assert not np.allclose(texts[0], texts[1])


def test_rows_are_unit_norm_float32() -> None:
    vectors = FakeEmbedder(64).embed_texts(["a", "b", "c"])
    assert vectors.dtype == np.float32
    assert vectors.shape == (3, 64)
    np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1.0, rtol=1e-6)


def test_empty_batch() -> None:
    assert FakeEmbedder(8).embed_images([]).shape == (0, 8)
