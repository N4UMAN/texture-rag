"""Holds non-negotiable 1 in place: weights must be free for commercial use.

If this fails because a model you want is not commercial-ok, that is a
decision to raise with the owner, not an assertion to soften (CLAUDE.md,
the checkpoint rule).
"""

from __future__ import annotations

import pytest

from tessera.core.config import Settings
from tessera.core.errors import UnknownModelError
from tessera.core.model_registry import MODELS, get_model


@pytest.mark.parametrize("key", sorted(MODELS))
def test_every_model_is_free_for_commercial_use(key: str) -> None:
    assert MODELS[key].commercial_ok, f"{key} is not commercial-ok"


@pytest.mark.parametrize("key", sorted(MODELS))
def test_entries_are_complete(key: str) -> None:
    spec = MODELS[key]
    assert spec.key == key
    assert spec.dim > 0
    assert spec.card_url.startswith("https://huggingface.co/")


def test_default_encoders_are_registered() -> None:
    defaults = Settings(_env_file=None)
    assert defaults.visual_encoder in MODELS
    assert defaults.text_encoder in MODELS


def test_unknown_key_is_a_typed_error() -> None:
    with pytest.raises(UnknownModelError):
        get_model("clip-vit-b32")
