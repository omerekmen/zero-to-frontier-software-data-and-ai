"""What do learning and scoring cost? Card payments: 142,403 known rows, 142,404 new ones, 29
columns. Two cores."""

import time
from collections.abc import Callable

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.svm import OneClassSVM

import data
import few
import forest
import tails
from robust import mahalanobis

type Work = Callable[[], object]

x, _strange = data.table("13_fraud", limit=None)
half = len(x) // 2
known, new = data.standardize(x[:half]), data.standardize(x[half:], x[:half])
some = known[np.random.default_rng(0).choice(half, 10_000, replace=False)]
less = new[:10_000]


def seconds(work: Work) -> float:
    start = time.perf_counter()
    work()
    return time.perf_counter() - start


def report(
    name: str, rows: int, scored: int, score: Work, fit: Work = lambda: None
) -> None:
    learning, scoring = seconds(fit), seconds(score)
    each = scoring * 1e6 / scored
    print(
        f"{name:32}{rows:9,}{scored:10,}{learning:9.2f}{scoring:10.2f}{each:14.1f}",
        flush=True,
    )


trees = IsolationForest(random_state=0)
near = NearestNeighbors(n_neighbors=20)
factor = LocalOutlierFactor(novelty=True)
machine = OneClassSVM()
print(f"{'':32}{'known':>9}{'scored':>10}{'fit s':>9}{'score s':>10}{'us per row':>14}")
report("tails", half, half, lambda: tails.score(known, new))
mean, cov = known.mean(0), np.cov(known.T)
report("Mahalanobis", half, half, lambda: mahalanobis(new, mean, cov))
report("8 random rows", half, half, lambda: few.score(known, new))
report("isolation forest, from scratch", half, half, lambda: forest.score(known, new))
report(
    "isolation forest, scikit-learn",
    half,
    half,
    lambda: trees.score_samples(new),
    lambda: trees.fit(known),
)
report(
    "20th neighbour",
    half,
    10_000,
    lambda: near.kneighbors(less),
    lambda: near.fit(known),
)
report(
    "local outlier factor",
    10_000,
    half,
    lambda: factor.score_samples(new),
    lambda: factor.fit(some),
)
report(
    "one-class machine",
    10_000,
    10_000,
    lambda: machine.score_samples(less),
    lambda: machine.fit(some),
)
