"""Why was this row flagged? In normal rows one column gets a wrong value. Is the row found,
and does the explanation name the right column? 36 columns of a satellite picture."""

import numpy as np

import data
from detectors import DETECTORS
from robust import mahalanobis

type Array = np.ndarray

ROWS = 1000


def replace_each(name: str, known: Array, rows: Array) -> Array:
    """How much the score falls when one column gets its median, for every row and column."""
    columns = known.shape[1]
    changed = np.repeat(rows[:, None], columns, axis=1)  # one copy of a row per column
    each = np.arange(columns)
    changed[:, each, each] = np.median(known, axis=0)
    scores = DETECTORS[name](known, np.vstack([rows, changed.reshape(-1, columns)]))
    return scores[: len(rows), None] - scores[len(rows) :].reshape(-1, columns)


def leave_each(known: Array, rows: Array) -> Array:
    """How much of the squared distance a column adds to the distance without it."""
    precision = np.linalg.pinv(np.cov(known.T), hermitian=True)
    return ((rows - known.mean(0)) @ precision) ** 2 / np.diag(precision)


x, strange = data.table("31_satimage-2")
rng = np.random.default_rng(0)
rows = rng.permutation(np.flatnonzero(~strange))
known = data.standardize(x[rows[2000:]])
normal, victims = np.split(data.standardize(x[rows[:2000]], x[rows[2000:]]), 2)
columns = known.shape[1]
print(f"{len(known):,} known rows, {columns} columns, {ROWS:,} rows with a wrong value")

# the shortcut for the distance without a column, against the distance itself
seven = np.delete(np.arange(columns), 7)
less, fewer = known[:, seven], victims[:, seven]
full = mahalanobis(victims, known.mean(0), np.cov(known.T))
saved = full - mahalanobis(fewer, less.mean(0), np.cov(less.T))
gap = np.abs(saved - leave_each(known, victims)[:, 7]).max()
print(f"largest error of the shortcut: {gap:.0e}")

where = rng.integers(columns, size=ROWS)
wild, swapped = victims.copy(), victims.copy()
wild[np.arange(ROWS), where] += np.where(rng.random(ROWS) < 0.5, -4, 4)
swapped[np.arange(ROWS), where] = known[rng.integers(len(known), size=ROWS), where]
for title, wrong in (
    ("4 standard deviations added", wild),
    ("value of another row", swapped),
):
    print(f"\n{title}\n{'':20}{'row found':>10}{'right column first':>20}")
    for name in ("tails", "8 random rows", "isolation forest", "Mahalanobis"):
        s = DETECTORS[name](known, np.vstack([normal, wrong]))
        hit = s[len(normal) :] > np.quantile(s[: len(normal)], 0.99)
        right = replace_each(name, known, wrong).argmax(1) == where
        print(f"{name:20}{hit.mean():10.1%}{right.mean():20.1%}")
    right = leave_each(known, wrong).argmax(1) == where
    print(f"{'  without the column':20}{'':10}{right.mean():20.1%}")
