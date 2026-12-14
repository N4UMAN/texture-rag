"""Score fusion across encoders. Owner writes this."""

from __future__ import annotations

from collections.abc import Mapping, Sequence


def fuse_scores(
    rankings: Mapping[str, Sequence[tuple[str, float]]],
    weights: Mapping[str, float],
) -> list[tuple[str, float]]:
    """Combine several ranked lists into one.

    Args:
        rankings: Encoder key to its ``(id, score)`` list, best first. Scores
            from different encoders are not on the same scale.
        weights: Encoder key to its weight. Keys missing here count as 0.

    Returns:
        ``(id, fused score)`` for every id in any input list, highest first,
        ties broken by id. The method (weighted score after normalisation, or
        reciprocal rank fusion) is the implementer's, measured against the
        eval set and recorded in ``docs/decisions.md``.
    """
    raise NotImplementedError("search.helpers.fusion.fuse_scores")
