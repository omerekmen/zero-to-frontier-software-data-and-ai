"""One regression tree on gradient pairs: the building block of every ensemble in this chapter.

Each training point i carries a gradient g_i and a curvature h_i. A split is scored by the
second-order gain, and a leaf predicts -G / (H + lambda), where G and H are the leaf's sums.
With g = -y, h = 1 and lambda = 0 this is the CART regression tree of 12.8, and for labels
0 and 1 its splits are the Gini splits. Gains are compared in the precision of g, and ties are
broken as in XGBoost's exact method: the lowest feature index, then the highest threshold.
"""

from dataclasses import dataclass

import numpy as np

type Array = np.ndarray


@dataclass(frozen=True)
class Params:
    max_depth: int | None = None
    min_samples_leaf: int = 1
    min_child_weight: float = 0.0
    reg_lambda: float = 0.0
    gamma: float = 0.0
    max_features: int | None = None
    sklearn_rule: bool = False


class Tree:
    """Nodes in parallel lists; feature = -1 marks a leaf. A point goes left if x < threshold,
    with thresholds in single precision, as in XGBoost; with sklearn_rule it goes left if
    x <= threshold, with thresholds in double precision, as in scikit-learn."""

    def __init__(self, params: Params, rng: np.random.Generator | None = None) -> None:
        self.params = params
        self.rng = rng
        self.feature: list[int] = []
        self.threshold: list[float] = []
        self.left: list[int] = []
        self.right: list[int] = []
        self.value: list[float] = []
        self.gain: list[float] = []

    def fit(self, x: Array, g: Array, h: Array) -> "Tree":
        p, real = self.params, np.result_type(g, np.float32)
        x, g, h = x.astype(np.float32), g.astype(real), h.astype(real)
        stack = [(self._leaf(g, h), np.arange(len(x)), 0)]
        while stack:
            node, rows, depth = stack.pop()
            if p.max_depth is not None and depth >= p.max_depth:
                continue
            split = self._best_split(x[rows], g[rows], h[rows])
            if split is None:
                continue
            j, threshold, gain = split
            goes_left = x[rows, j] < threshold
            children = []
            for side in (rows[goes_left], rows[~goes_left]):
                children.append(self._leaf(g[side], h[side]))
                stack.append((children[-1], side, depth + 1))
            self.feature[node], self.threshold[node] = j, threshold
            self.left[node], self.right[node] = children
            self.gain[node] = gain
        return self

    def _leaf(self, g: Array, h: Array) -> int:
        big_g, big_h = g.sum(dtype=np.float64), h.sum(dtype=np.float64)
        self.feature.append(-1)
        self.threshold.append(0.0)
        self.left.append(-1)
        self.right.append(-1)
        self.value.append(float(-big_g / (big_h + self.params.reg_lambda)))
        self.gain.append(0.0)
        return len(self.feature) - 1

    def _best_split(
        self, x: Array, g: Array, h: Array
    ) -> tuple[int, float, float] | None:
        """The best split over all features, or over max_features random ones. If none of the
        drawn features can split the node, draw more, as scikit-learn does."""
        p = x.shape[1]
        if self.params.max_features is None or self.rng is None:
            return self._scan(x, g, h, np.arange(p))
        order, m = self.rng.permutation(p), self.params.max_features
        for start in range(0, p, m):
            split = self._scan(x, g, h, np.sort(order[start : start + m]))
            if split is not None:
                return split
        return None

    def _scan(
        self, x: Array, g: Array, h: Array, features: Array
    ) -> tuple[int, float, float] | None:
        """Sort each feature, then read every split off running sums from the right."""
        q, n = self.params, len(x)
        if n < 2 * q.min_samples_leaf:
            return None
        order = np.argsort(x[:, features], axis=0, kind="stable")[::-1]
        xs = np.take_along_axis(x[:, features], order, axis=0)
        g_right = np.cumsum(g[order], axis=0, dtype=np.float64)[:-1]
        h_right = np.cumsum(h[order], axis=0, dtype=np.float64)[:-1]
        big_g, big_h = g.sum(dtype=np.float64), h.sum(dtype=np.float64)
        g_left, h_left = big_g - g_right, big_h - h_right
        lam, real = q.reg_lambda, g.dtype.type
        parent = real(big_g**2 / (big_h + lam))
        with np.errstate(divide="ignore", invalid="ignore"):
            gain = g_left**2 / (h_left + lam) + g_right**2 / (h_right + lam) - parent
        n_right = np.arange(1, n)[:, None]
        allowed = (
            (xs[:-1] > xs[1:])
            & (h_left >= q.min_child_weight)
            & (h_right >= q.min_child_weight)
            & (n_right >= q.min_samples_leaf)
            & (n - n_right >= q.min_samples_leaf)
        )
        gain = np.where(allowed, gain, -np.inf).astype(real)
        rows = gain.argmax(axis=0)
        k = int(gain[rows, np.arange(len(features))].argmax())
        i, best = rows[k], float(gain[rows[k], k])
        if best <= max(2 * q.gamma, float(np.finfo(real).eps) * abs(float(parent))):
            return None
        high, low = xs[i, k], xs[i + 1, k]
        if q.sklearn_rule:
            threshold = float(low) / 2 + float(high) / 2
        else:
            middle = np.float32(0.5) * (low + high)
            threshold = float(high if middle == low else middle)
        return int(features[k]), threshold, best / 2

    def apply(self, x: Array) -> Array:
        """The leaf that each row reaches."""
        feature, threshold = np.array(self.feature), np.array(self.threshold)
        left, right = np.array(self.left), np.array(self.right)
        x, node = x.astype(np.float32), np.zeros(len(x), dtype=int)
        while (inner := np.flatnonzero(feature[node] >= 0)).size:
            at = node[inner]
            v, t = x[inner, feature[at]], threshold[at]
            goes_left = v <= t if self.params.sklearn_rule else v < t
            node[inner] = np.where(goes_left, left[at], right[at])
        return node

    def predict(self, x: Array) -> Array:
        return np.array(self.value)[self.apply(x)]

    @property
    def n_leaves(self) -> int:
        return self.feature.count(-1)
