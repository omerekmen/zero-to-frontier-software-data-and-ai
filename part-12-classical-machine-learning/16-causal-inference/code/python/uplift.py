"""Uplift: for whom does the treatment do most? Learned from an experiment, and judged by one."""

from collections.abc import Callable

import numpy as np
from sklearn.base import RegressorMixin, clone

type Array = np.ndarray
type Score = Callable[[Array], Array]


def two_models(x: Array, treated: Array, y: Array, model: RegressorMixin) -> Score:
    """One model for each group (T-learner). The uplift is the difference of the two."""
    yes = clone(model).fit(x[treated], y[treated])
    no = clone(model).fit(x[~treated], y[~treated])
    return lambda new: yes.predict(new) - no.predict(new)


def crossed(x: Array, treated: Array, y: Array, model: RegressorMixin) -> Score:
    """Everybody's effect is guessed with the model of the other group, and then learned
    (X-learner of Künzel and others, 2019)."""
    yes = clone(model).fit(x[treated], y[treated])
    no = clone(model).fit(x[~treated], y[~treated])
    a = clone(model).fit(x[treated], y[treated] - no.predict(x[treated]))
    b = clone(model).fit(x[~treated], yes.predict(x[~treated]) - y[~treated])
    share = treated.mean()
    return lambda new: (1 - share) * a.predict(new) + share * b.predict(new)


def curve(score: Array, treated: Array, y: Array) -> Array:
    """The gain per person if only the k people with the highest scores are treated, for all
    k. It comes from an experiment on people whom the model has not seen."""
    order = np.argsort(-score, kind="stable")
    t, v = treated[order], y[order]
    a, b = np.cumsum(t), np.cumsum(~t)
    yes = np.cumsum(v * t) / np.maximum(a, 1)
    no = np.cumsum(v * ~t) / np.maximum(b, 1)
    return (yes - no) * np.arange(1, len(v) + 1) / len(v)


def qini(score: Array, treated: Array, y: Array) -> float:
    """The area between the curve and the straight line of a random order."""
    gain = curve(score, treated, y)
    line = gain[-1] * np.arange(1, len(gain) + 1) / len(gain)
    return float((gain - line).mean())
