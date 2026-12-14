"""``RecallHarness``: recall@k over a labelled photo set. Owner writes this."""

from __future__ import annotations

from collections.abc import Sequence

from tessera.modules.eval.schemas import EvalCase, EvalReport
from tessera.modules.search.protocols import Searcher


class RecallHarness:
    """An ``Evaluator`` over any ``Searcher``.

    Contract:

    * A case is a hit at k if ``expected_material_id`` is among the first k
      material ids returned for its photo (with its crop applied).
    * ``recall_at[k]`` = hits at k / number of cases.
    * Every case that misses at ``max(k_values)`` is listed in ``misses``.
    * ``config`` records what was measured (encoders, fusion weights) so two
      reports can be compared. The caller writes the report to
      ``docs/measurements/YYYY-MM-DD-<slug>/``.
    * No randomness: the same searcher and cases give the same report.

    Args:
        searcher: The pipeline under test.
        config: Labels describing ``searcher``, copied into the report.
    """

    def __init__(
        self, searcher: Searcher, config: dict[str, str] | None = None
    ) -> None:
        raise NotImplementedError("eval.services.harness.RecallHarness")

    def run(
        self, cases: Sequence[EvalCase], k_values: Sequence[int] = (1, 5)
    ) -> EvalReport:
        """Run every case and report recall at each k."""
        raise NotImplementedError("eval.services.harness.RecallHarness")
