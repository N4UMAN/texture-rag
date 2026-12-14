"""The evaluation seam."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from tessera.modules.eval.schemas import EvalCase, EvalReport


class Evaluator(Protocol):
    """Scores a searcher against a labelled set of real photos."""

    def run(
        self, cases: Sequence[EvalCase], k_values: Sequence[int] = (1, 5)
    ) -> EvalReport:
        """Run every case and report recall at each k.

        Args:
            cases: Labelled queries. Must be non-empty.
            k_values: The cut-offs to report, e.g. ``(1, 5)``.

        Returns:
            Recall@k for each k, as a fraction in [0, 1], and the misses.
        """
        ...
