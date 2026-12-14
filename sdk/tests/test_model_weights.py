"""Load check for the real weights. Deselected by default: `pytest -m models`.

Needs the `[models]` extra, torch, and `scripts/fetch_weights.py` run first. It
proves each registered model loads on CPU and that the registry's `dim` is the
length a forward pass actually produces. It is not an embedder: those stay
stubs for the owner.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

from tessera.core.model_registry import get_model

pytestmark = pytest.mark.models

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


def _test_image() -> Image.Image:
    rng = np.random.default_rng(0)
    return Image.fromarray(rng.integers(0, 256, (224, 224, 3), dtype=np.uint8))


def _weights(key: str) -> Path:
    folder = MODELS_DIR / key
    if not (folder / "config.json").exists():
        pytest.fail(f"no weights in {folder}; run scripts/fetch_weights.py")
    return folder


def _pooled(output: Any) -> Any:
    # transformers returns a tensor from get_image_features in v4 and a model
    # output with pooler_output in v5; accept both.
    return getattr(output, "pooler_output", output)


def test_dinov2_loads_and_matches_registry_dim() -> None:
    import torch
    from transformers import AutoImageProcessor, AutoModel

    spec = get_model("dinov2-s")
    folder = _weights(spec.key)
    processor = AutoImageProcessor.from_pretrained(folder)
    model = AutoModel.from_pretrained(folder).eval()
    with torch.no_grad():
        output = model(**processor(images=_test_image(), return_tensors="pt"))
    assert output.pooler_output.shape == (1, spec.dim)


def test_siglip2_loads_and_matches_registry_dim() -> None:
    import torch
    from transformers import AutoModel, AutoProcessor

    spec = get_model("siglip2")
    folder = _weights(spec.key)
    processor = AutoProcessor.from_pretrained(folder)
    model = AutoModel.from_pretrained(folder).eval()
    with torch.no_grad():
        image = _pooled(
            model.get_image_features(
                **processor(images=_test_image(), return_tensors="pt")
            )
        )
        text = _pooled(
            model.get_text_features(
                **processor(
                    text=["wet mossy cobblestone"],
                    padding="max_length",
                    max_length=64,
                    return_tensors="pt",
                )
            )
        )
    assert image.shape == (1, spec.dim)
    assert text.shape == (1, spec.dim)
