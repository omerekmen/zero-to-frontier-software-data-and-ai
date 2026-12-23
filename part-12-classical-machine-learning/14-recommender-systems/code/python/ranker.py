"""Learning to rank: trees that learn where a swap would change NDCG most (LambdaMART)."""

import numpy as np
import xgboost as xgb

type Array = np.ndarray

SETTINGS = {
    "eta": 0.1,
    "max_depth": 6,
    "min_child_weight": 1.0,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "nthread": 2,
    "seed": 0,
    "disable_default_eval_metric": True,
}


class SwapGradient:
    """The gradient of LambdaRank (Burges, 2010) for lists of equal length.

    Every pair of a liked and another book pulls the two apart: by how unsure the scores
    are about their order, times what NDCG would change if they swapped places."""

    def __init__(self, liked: Array) -> None:
        lists, self.length = liked.shape
        place = np.arange(self.length)
        good, bad = liked[:, :, None] > 0, liked[:, None, :] == 0
        which, i, j = np.nonzero(good & bad)  # pairs within the same list
        self.good, self.bad = which * self.length + i, which * self.length + j
        gain = 1 / np.log2(place + 2.0)
        self.gain = np.where(place < 10, gain, 0.0)
        count = np.minimum((liked > 0).sum(1), 10)
        ideal = np.append(0, np.cumsum(self.gain))[count]
        self.unit = 1 / ideal[which]
        self.lists = lists

    def __call__(self, scores: Array, _: xgb.DMatrix) -> tuple[Array, Array]:
        table = scores.reshape(self.lists, self.length)
        order = np.argsort(-table, axis=1, kind="stable")
        place = np.empty_like(order)
        np.put_along_axis(place, order, np.arange(self.length)[None, :], 1)
        gain = self.gain[place.ravel()]
        change = np.abs(gain[self.good] - gain[self.bad]) * self.unit
        unsure = 1 / (1 + np.exp(scores[self.good] - scores[self.bad]))
        pull, curve = change * unsure, change * unsure * (1 - unsure)
        n = len(scores)
        gradient = np.bincount(self.bad, pull, n) - np.bincount(self.good, pull, n)
        curvature = np.bincount(self.bad, curve, n) + np.bincount(self.good, curve, n)
        return gradient, np.maximum(curvature, 1e-6)
