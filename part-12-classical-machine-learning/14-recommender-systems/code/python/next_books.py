"""Ask for what is wanted: which books does a reader like next, given the books so far?

Not "which book is missing in this row" but a regression from the past to the period that
follows it. The model is linear and is solved in one step."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve
from scipy.sparse import csr_array

from data import Ratings

type Array = np.ndarray


@dataclass(frozen=True)
class NextBooks:
    base: Array  # how often a book is liked in one period, for a reader without a past
    weights: Array  # what every known book adds

    def __call__(self, seen: csr_array) -> Array:
        return seen @ self.weights + self.base


def fit(
    ratings: Ratings,
    period: float = 0.05,
    penalty: float = 1000.0,
    least: int = 5,
    memory: int | None = None,
) -> NextBooks:
    """Learns from the last `period` of the ratings and from all that came before it, or only
    from the last `memory` books of every reader before it."""
    past, target = ratings.part(0, 1 - period), ratings.part(1 - period, 1)
    seen, liked = past.matrix(), target.where(target.stars >= 4).matrix()
    # readers who joined during the period rate their old favourites first: leave them out
    ready = (np.diff(seen.indptr) >= least) & (np.diff(liked.indptr) > 0)
    if memory is not None:
        seen = past.latest(memory).matrix()
    seen, liked = seen[ready], liked[ready]
    n, mean_seen, mean_liked = seen.shape[0], seen.mean(0), liked.mean(0)
    gram = (seen.T @ seen).toarray() - n * np.outer(mean_seen, mean_seen)
    cross = (seen.T @ liked).toarray() - n * np.outer(mean_seen, mean_liked)
    gram[np.diag_indices_from(gram)] += penalty
    weights = solve(gram, cross, overwrite_a=True, overwrite_b=True, assume_a="pos")
    return NextBooks(mean_liked - mean_seen @ weights, weights)
