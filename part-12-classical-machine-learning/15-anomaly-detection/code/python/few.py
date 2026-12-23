"""A stranger knows nobody: how far is it to the nearest of a few random rows?"""

import numpy as np
from scipy.spatial.distance import cdist

type Array = np.ndarray


def score(
    known: Array, new: Array, rows: int = 8, draws: int = 100, seed: int = 0
) -> Array:
    """The mean over many draws of the distance to the nearest of `rows` random known rows."""
    rng, total = np.random.default_rng(seed), np.zeros(len(new))
    for _ in range(draws):
        picked = rng.choice(len(known), rows, replace=False)
        distance = cdist(new, known[picked])
        if new is known:  # no row is its own neighbour
            distance[picked, np.arange(rows)] = np.inf
        total += distance.min(1)
    return total / draws
