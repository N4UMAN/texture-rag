"""Colour similarity on Lab histograms. Owner writes this."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from PIL import Image


def lab_histogram(image: Image.Image, bins: int = 8) -> NDArray[np.float32]:
    """Return a normalised 3-D histogram of ``image`` in CIE Lab.

    Args:
        image: Any mode; converted to RGB, then Lab.
        bins: Bins per channel; the result has ``bins ** 3`` entries.

    Returns:
        A flat float32 array summing to 1.
    """
    raise NotImplementedError("search.utils.colour.lab_histogram")


def histogram_distance(a: NDArray[np.float32], b: NDArray[np.float32]) -> float:
    """Return a distance between two histograms from ``lab_histogram``.

    0 means identical; larger means less alike. Symmetric. The metric (chi
    squared, Bhattacharyya, earth mover's) is the implementer's choice.
    """
    raise NotImplementedError("search.utils.colour.histogram_distance")
