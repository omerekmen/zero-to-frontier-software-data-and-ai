"""Strange is what has no close neighbours, or fewer than its neighbours have."""

import numpy as np
from scipy.spatial import KDTree

type Array = np.ndarray


def distance(known: Array, new: Array, k: int) -> Array:
    """The distance to the k-th nearest known row."""
    return KDTree(known).query(new, [k], workers=-1)[0][:, 0]


def local_outlier_factor(x: Array, k: int = 20) -> Array:
    """How much emptier it is around a row than around its neighbours (Breunig et al., 2000)."""
    far, who = KDTree(x).query(x, k + 1, workers=-1)
    far, who = far[:, 1:], who[:, 1:]  # the first neighbour is the row itself
    reach = np.maximum(far, far[who, -1])  # at least as far as the neighbour's own k-th
    density = 1 / np.maximum(reach.mean(1), 1e-10)
    return density[who].mean(1) / density
