"""The vector index seam: top-k nearest neighbours by cosine similarity."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np
from numpy.typing import NDArray


class VectorIndex(Protocol):
    """An in-memory nearest-neighbour index over unit-norm vectors."""

    def build(self, ids: Sequence[str], vectors: NDArray[np.float32]) -> None:
        """Replace the index contents.

        Args:
            ids: One id per row of ``vectors`` (preview ids, in practice).
            vectors: Shape ``(len(ids), dim)``, float32, unit-norm rows.

        Raises:
            InvalidInputError: If ``len(ids)`` differs from the row count.
        """
        ...

    def search(self, query: NDArray[np.float32], k: int) -> list[tuple[str, float]]:
        """Return the ``k`` nearest ids to ``query``.

        Args:
            query: Shape ``(dim,)``, unit-norm.
            k: How many to return; fewer if the index holds fewer.

        Returns:
            ``(id, cosine similarity)`` pairs, highest similarity first. Ties
            broken by id, so results are deterministic. Empty index, empty list.

        Raises:
            InvalidInputError: If ``query``'s length differs from the index dim.
        """
        ...

    def __len__(self) -> int:
        """Number of vectors in the index."""
        ...
