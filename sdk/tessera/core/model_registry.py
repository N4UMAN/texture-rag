"""Every model this SDK can load, in one file.

Non-negotiable 1: weights must be free for commercial use. Each entry's
licence was read off its Hugging Face model card; the URLs are in
``docs/decisions.md``. ``tests/test_model_registry.py`` fails if an entry is
added with ``commercial_ok=False``.
"""

from __future__ import annotations

from dataclasses import dataclass

from tessera.core.errors import UnknownModelError


@dataclass(frozen=True, slots=True)
class ModelSpec:
    """One registered model.

    Attributes:
        key: Short id used in settings, folder names and the ``encoder``
            column of the catalog. Never changes once vectors exist under it.
        hf_id: Hugging Face repository id.
        dim: Length of the embedding vector this model produces.
        licence: SPDX-style licence id from the model card.
        card_url: The model card the licence was read from.
        commercial_ok: Whether the licence allows commercial use.
    """

    key: str
    hf_id: str
    dim: int
    licence: str
    card_url: str
    commercial_ok: bool


MODELS: dict[str, ModelSpec] = {
    spec.key: spec
    for spec in (
        ModelSpec(
            key="dinov2-s",
            hf_id="facebook/dinov2-small",
            # hidden_size in the repo's config.json.
            dim=384,
            licence="apache-2.0",
            card_url="https://huggingface.co/facebook/dinov2-small",
            commercial_ok=True,
        ),
        ModelSpec(
            key="siglip2",
            hf_id="google/siglip2-base-patch16-384",
            # The repo's config.json omits hidden_size; 768 was confirmed by a CPU
            # forward pass of image and text features (tests/test_model_weights.py,
            # 2026-12-13).
            dim=768,
            licence="apache-2.0",
            card_url="https://huggingface.co/google/siglip2-base-patch16-384",
            commercial_ok=True,
        ),
    )
}


def get_model(key: str) -> ModelSpec:
    """Look up a registered model.

    Args:
        key: A registry key, e.g. ``"dinov2-s"``.

    Returns:
        The model's spec.

    Raises:
        UnknownModelError: If ``key`` is not registered.
    """
    try:
        return MODELS[key]
    except KeyError:
        known = ", ".join(sorted(MODELS))
        raise UnknownModelError(f"unknown model {key!r}; known: {known}") from None
