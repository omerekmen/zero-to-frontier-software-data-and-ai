"""Does the scale of the columns matter? Mean AUC over the 47 tables with four ways to prepare
the same columns."""

import numpy as np
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

import data
from detectors import DETECTORS

type Array = np.ndarray


def median_scale(x: Array) -> Array:
    """Median and median distance; the standard deviation where more than half are equal."""
    away = x - np.median(x, axis=0)
    spread = 1.4826 * np.median(np.abs(away), axis=0)
    return away / np.where(spread > 0, spread, x.std(0))


def ranks(x: Array) -> Array:
    return np.apply_along_axis(rankdata, 0, x) / len(x)


WAYS = {
    "as they are": lambda x: x,
    "standard deviations": data.standardize,
    "median distances": median_scale,
    "ranks": ranks,
}
CHOSEN = ("8 random rows", "20th neighbour", "isolation forest", "tails")
result = {(way, name): 0.0 for way in WAYS for name in CHOSEN}
for table in data.names():
    x, strange = data.table(table)
    for way, prepare in WAYS.items():
        z = prepare(x)
        for name in CHOSEN:
            auc = roc_auc_score(strange, DETECTORS[name](z, z))
            result[way, name] += float(auc) / len(data.names())
print(f"{'':22}" + "".join(f"{name:>18}" for name in CHOSEN))
for way in WAYS:
    print(f"{way:22}" + "".join(f"{result[way, name]:18.3f}" for name in CHOSEN))
