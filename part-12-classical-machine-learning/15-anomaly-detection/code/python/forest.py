"""Isolation forest (Liu, Ting and Zhou, 2008): cut at random until every row is alone. What
is strange is alone early."""

import numpy as np

type Array = np.ndarray
# A tree is a leaf with a number of rows, or a cut (column, place) with two sides.
type Tree = int | tuple[int, float, Tree, Tree]


def usual(n: int) -> float:
    """The mean number of cuts that separate one of n rows from the others."""
    return 2 * float(np.sum(1 / np.arange(2, n + 1)))


def grow(x: Array, room: int, rng: np.random.Generator) -> Tree:
    """Cuts a random column at a random place, and then both sides again."""
    low, high = x.min(0), x.max(0)
    columns = np.flatnonzero(high > low)
    if room == 0 or len(columns) == 0:
        return len(x)
    column = int(rng.choice(columns))
    cut = float(rng.uniform(low[column], high[column]))
    side = x[:, column] <= cut
    return column, cut, grow(x[side], room - 1, rng), grow(x[~side], room - 1, rng)


def depth(tree: Tree, x: Array) -> Array:
    """The number of cuts for every row, and what a leaf with several rows would still need."""
    if isinstance(tree, int):
        return np.full(len(x), usual(tree))
    column, cut, left, right = tree
    side, cuts = x[:, column] <= cut, np.ones(len(x))
    cuts[side] += depth(left, x[side])
    cuts[~side] += depth(right, x[~side])
    return cuts


def score(
    known: Array, new: Array, trees: int = 100, rows: int = 256, seed: int = 0
) -> Array:
    """Between 0 and 1. About 0.5 is normal, and the closer to 1 the stranger."""
    rng, rows = np.random.default_rng(seed), min(rows, len(known))
    total, room = np.zeros(len(new)), int(np.ceil(np.log2(rows)))
    for _ in range(trees):
        some = known[rng.choice(len(known), rows, replace=False)]
        total += depth(grow(some, room, rng), new)
    return 2 ** (-total / trees / usual(rows))
