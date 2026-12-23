"""Effects without a lottery, for the case that every common cause of treatment and outcome is
known. Any two models of scikit-learn do the learning."""

import math

import numpy as np
from sklearn.base import ClassifierMixin, RegressorMixin, clone
from sklearn.model_selection import StratifiedKFold

from trial import Effect

type Array = np.ndarray


def learn(
    x: Array,
    treated: Array,
    y: Array,
    outcome: RegressorMixin,
    chance: ClassifierMixin,
    folds: int = 5,
) -> tuple[Array, Array, Array]:
    """For every row, from models that have not seen it: the outcome with the treatment, the
    outcome without it, and the chance of being treated."""
    yes, no, share = (np.empty(len(y)) for _ in range(3))
    parts = StratifiedKFold(folds, shuffle=True, random_state=0)
    for known, new in parts.split(x, treated):
        a, b = known[treated[known]], known[~treated[known]]
        yes[new] = clone(outcome).fit(x[a], y[a]).predict(x[new])
        no[new] = clone(outcome).fit(x[b], y[b]).predict(x[new])
        share[new] = (
            clone(chance).fit(x[known], treated[known]).predict_proba(x[new])[:, 1]
        )
    return yes, no, share


def standardized(yes: Array, no: Array) -> float:
    """First way: predict both outcomes for everybody, and compare."""
    return float((yes - no).mean())


def weighted(y: Array, treated: Array, share: Array) -> float:
    """Second way: rows that seldom end up in their group speak for many others."""
    a, b = 1 / share[treated], 1 / (1 - share[~treated])
    return float(np.average(y[treated], weights=a) - np.average(y[~treated], weights=b))


def doubly_robust(
    y: Array, treated: Array, yes: Array, no: Array, share: Array
) -> Effect:
    """Both at once: the difference of the predictions, corrected by the weighted errors that
    they make where the truth is known. One of the two models may be wrong."""
    error = np.where(treated, (y - yes) / share, (no - y) / (1 - share))
    score = yes - no + error
    return Effect(float(score.mean()), float(score.std(ddof=1)) / math.sqrt(len(y)))


def on_the_treated(y: Array, treated: Array, no: Array, share: Array) -> Effect:
    """The effect on those who were treated: the others are weighted until they look like
    them. Again, what remains after the prediction is compared."""
    a, b = (y - no)[treated], (y - no)[~treated]
    odds = share[~treated] / (1 - share[~treated])
    weight = odds / odds.sum()
    others = float((weight * b).sum())
    variance = a.var(ddof=1) / len(a) + ((weight * (b - others)) ** 2).sum()
    return Effect(float(a.mean()) - others, math.sqrt(variance))
