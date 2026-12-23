"""A border around the data: the one-class support vector machine (Schoelkopf et al., 2001),
solved by moving weight between two rows at a time (chapter 12.7)."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial.distance import cdist

type Array = np.ndarray


@dataclass(frozen=True)
class Border:
    rows: Array  # the support vectors
    weights: Array
    level: float  # what the weighted similarity is on the border
    gamma: float

    def score(self, new: Array) -> Array:
        """Negative inside the border, positive outside."""
        similar = np.exp(-self.gamma * cdist(new, self.rows) ** 2)
        return self.level - similar @ self.weights


def fit(x: Array, nu: float, gamma: float, tolerance: float = 1e-4) -> Border:
    """At most a share `nu` of the rows is left outside."""
    n = len(x)
    similar = np.exp(-gamma * cdist(x, x) ** 2)
    most = 1 / (nu * n)  # no row may carry more weight than this
    weights = np.clip(1 - most * np.arange(n), 0, most)  # start with the first rows
    near = similar @ weights
    while True:
        gains = np.where(weights < most - 1e-12, near, np.inf)
        gives = np.where(weights > 1e-12, near, -np.inf)
        i, j = int(gains.argmin()), int(gives.argmax())
        if gives[j] - gains[i] < tolerance * gives[j]:
            break
        step = (near[j] - near[i]) / (2 - 2 * similar[i, j])
        step = min(step, most - weights[i], weights[j])
        weights[i] += step
        weights[j] -= step
        near += step * (similar[i] - similar[j])
    free = (weights > 1e-9) & (weights < most - 1e-9)
    level = near[free].mean() if free.any() else (gains[i] + gives[j]) / 2
    used = weights > 1e-9
    return Border(x[used], weights[used], float(level), gamma)
