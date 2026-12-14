"""``NumpyExactIndex``: brute-force cosine search. Owner writes this."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray


class NumpyExactIndex:
    """A ``VectorIndex`` that scores every vector on every query.

    Exact, no approximation: below ~50k previews a single matrix-vector
    product is fast enough and needs no index structure (PLAN.md). This is the
    baseline every later index is measured against.

    Contract: see ``index/protocols.py``. Rows are assumed unit-norm, so the
    dot product is the cosine similarity. Ties broken by id ascending.
    """

    def build(self, ids: Sequence[str], vectors: NDArray[np.float32]) -> None:
        """Replace the index with ``vectors``, one row per id."""
        raise NotImplementedError("index.services.exact.NumpyExactIndex")

    def search(self, query: NDArray[np.float32], k: int) -> list[tuple[str, float]]:
        """Return the ``k`` most similar ``(id, score)`` pairs, best first."""
        raise NotImplementedError("index.services.exact.NumpyExactIndex")

    def __len__(self) -> int:
        """Number of vectors in the index."""
        raise NotImplementedError("index.services.exact.NumpyExactIndex")
