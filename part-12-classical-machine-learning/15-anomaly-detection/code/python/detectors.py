"""Eight detectors with one interface: known rows and new rows in, scores out. If the new rows
are the known rows, no row counts as its own neighbour. Nobody says which rows are strange."""

from collections.abc import Callable

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.svm import OneClassSVM

import few
import tails
from robust import mahalanobis

type Array = np.ndarray
type Detector = Callable[[Array, Array], Array]


def ellipse(known: Array, new: Array) -> Array:
    return mahalanobis(new, known.mean(0), np.cov(known.T))


def neighbour(k: int) -> Detector:
    def score(known: Array, new: Array) -> Array:
        model = NearestNeighbors(n_neighbors=k).fit(known)
        return model.kneighbors(None if new is known else new)[0][:, -1]

    return score


def outlier_factor(known: Array, new: Array) -> Array:
    if new is known:
        return -LocalOutlierFactor().fit(known).negative_outlier_factor_
    return -LocalOutlierFactor(novelty=True).fit(known).score_samples(new)


def isolation(known: Array, new: Array) -> Array:
    forest = IsolationForest(n_estimators=300, random_state=0)
    return -forest.fit(known).score_samples(new)


def one_class(known: Array, new: Array) -> Array:
    return -OneClassSVM().fit(known).decision_function(new)


DETECTORS: dict[str, Detector] = {
    "tails": tails.score,
    "Mahalanobis": ellipse,
    "5th neighbour": neighbour(5),
    "20th neighbour": neighbour(20),
    "local outlier factor": outlier_factor,
    "isolation forest": isolation,
    "one-class machine": one_class,
    "8 random rows": few.score,
}
