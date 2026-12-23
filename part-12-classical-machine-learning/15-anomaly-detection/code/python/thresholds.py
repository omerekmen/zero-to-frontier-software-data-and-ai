"""From a score to an alarm: p-values, a limit on false alarms, and thresholds beyond the
largest value seen."""

import numpy as np

type Array = np.ndarray


def p_values(calibration: Array, scores: Array) -> Array:
    """The share of normal scores that are at least as high, the new one included."""
    old = np.sort(calibration)
    higher = len(old) - np.searchsorted(old, scores, "left")
    return (1 + higher) / (1 + len(old))


def alarms(p: Array, share: float) -> Array:
    """Which p-values to act on, so that on average at most this share of the alarms is false
    (Benjamini and Hochberg, 1995)."""
    order = np.argsort(p)
    passed = np.flatnonzero(p[order] <= share * np.arange(1, len(p) + 1) / len(p))
    chosen = np.zeros(len(p), bool)
    if len(passed):
        chosen[order[: passed[-1] + 1]] = True
    return chosen


def pareto(excess: Array) -> tuple[float, float]:
    """Shape and scale of a generalized Pareto distribution, from two weighted means (Hosking
    and Wallis, 1987)."""
    e, n = np.sort(excess), len(excess)
    mean = e.mean()
    weighted = float(np.arange(n)[::-1] @ e / (n * (n - 1)))
    shape = 2 - mean / (mean - 2 * weighted)
    return float(shape), float(2 * mean * weighted / (mean - 2 * weighted))


def beyond(scores: Array, rate: float, top: float = 0.05) -> float:
    """The value that is exceeded with probability `rate`, even if no score is that high yet."""
    start = float(np.quantile(scores, 1 - top))
    shape, scale = pareto(scores[scores > start] - start)
    ratio = top / rate
    if abs(shape) < 1e-6:
        return start + scale * float(np.log(ratio))
    return start + scale / shape * (ratio**shape - 1)
