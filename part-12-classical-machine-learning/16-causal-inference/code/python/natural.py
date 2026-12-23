"""Experiments that nobody planned: a rule with a sharp border, and a nudge from outside."""

import math

import numpy as np

from trial import Effect, compare

type Array = np.ndarray


def jump(x: Array, y: Array, border: float, width: float) -> Effect:
    """Regression discontinuity: a straight line on each side of the border, in which close
    rows count more, and the step between the two at the border."""
    near = np.abs(x - border) < width
    gap, y = x[near] - border, y[near]
    right = (gap > 0).astype(float)
    weight = 1 - np.abs(gap) / width
    columns = np.column_stack([right, np.ones(len(gap)), gap, right * gap])
    inverse = np.linalg.inv((columns * weight[:, None]).T @ columns)
    slopes = inverse @ (columns * weight[:, None]).T @ y
    scores = columns * (weight * (y - columns @ slopes))[:, None]
    spread = inverse @ (scores.T @ scores) @ inverse
    return Effect(float(slopes[0]), math.sqrt(spread[0, 0] * len(y) / (len(y) - 4)))


def nudge(y: Array, took: Array, pushed: Array) -> Effect:
    """An instrument: a lottery that pushes some people to do something. The effect of doing it
    on those who react to the push is the effect of the push on y, divided by its effect on
    how many do it (Wald)."""
    ratio = compare(y, pushed).value / compare(took, pushed).value
    return Effect(
        ratio,
        compare(y - ratio * took, pushed).error / abs(compare(took, pushed).value),
    )
