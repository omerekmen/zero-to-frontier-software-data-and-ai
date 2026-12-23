"""Experiments with two groups: the effect and its uncertainty, the size that a test needs, a
check of the lottery, less noise from the past (CUPED), ratios, and an interval for people who
cannot wait."""

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import chi2, norm

type Array = np.ndarray


@dataclass(frozen=True)
class Effect:
    value: float
    error: float  # the standard error

    def interval(self, level: float = 0.95) -> tuple[float, float]:
        reach = float(norm.ppf(0.5 + level / 2)) * self.error
        return self.value - reach, self.value + reach

    def p_value(self) -> float:
        return float(2 * norm.sf(abs(self.value / self.error)))


def compare(y: Array, treated: Array) -> Effect:
    """The difference of the two means. The groups may vary by different amounts."""
    a, b = y[treated], y[~treated]
    error = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return Effect(float(a.mean() - b.mean()), error)


def group_size(spread: float, effect: float, power: float = 0.8) -> int:
    """How many people each group needs to find an effect with this probability."""
    z = float(norm.ppf(0.975) + norm.ppf(power))
    return math.ceil(2 * (z * spread / effect) ** 2)


def lottery_check(counts: Array, shares: Array) -> float:
    """A p-value: could a lottery with these shares have made groups of these sizes?"""
    expected = counts.sum() * shares / shares.sum()
    return float(chi2.sf(((counts - expected) ** 2 / expected).sum(), len(counts) - 1))


def without_past(y: Array, before: Array) -> Array:
    """CUPED: takes out what a number from before the experiment already explains."""
    slope = np.cov(before, y)[0, 1] / before.var(ddof=1)
    return y - slope * (before - before.mean())


def compare_ratio(total: Array, count: Array, treated: Array) -> Effect:
    """The difference of two ratios such as revenue per order. The lottery drew customers,
    so the uncertainty comes from the customers and not from the orders (delta method)."""
    ratios, variance = [], 0.0
    for group in (treated, ~treated):
        t, c = total[group], count[group]
        ratios.append(float(t.sum() / c.sum()))
        rest = t - ratios[-1] * c
        variance += rest.var(ddof=1) / len(t) / c.mean() ** 2
    return Effect(ratios[0] - ratios[1], math.sqrt(variance))


def anytime(effect: Effect, people: int, planned: int, level: float = 0.95) -> float:
    """Half the width of an interval that is right at all looks together. It is narrowest,
    compared with the usual one, when about as many people as planned have been seen."""
    start = planned / 8.2
    looks = (1 + start / people) * math.log((1 + people / start) / (1 - level) ** 2)
    return effect.error * math.sqrt(looks)
