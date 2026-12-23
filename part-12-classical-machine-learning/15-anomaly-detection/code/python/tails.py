"""One column at a time: how rare is each value, counted from the nearer end?"""

import numpy as np

type Array = np.ndarray


def score(known: Array, new: Array) -> Array:
    """For every row the sum over the columns of -log(share of known values at least as far
    out). The idea of ECOD (Li et al., 2022), without its rule for skewed columns."""
    n, total = len(known), np.zeros(len(new))
    for old, column in zip(np.sort(known, axis=0).T, new.T):
        below = np.searchsorted(old, column, "right") / n
        above = 1 - np.searchsorted(old, column, "left") / n
        share = np.minimum(2 * np.minimum(below, above), 1)
        total -= np.log(np.maximum(share, 1 / (n + 1)))
    return total
