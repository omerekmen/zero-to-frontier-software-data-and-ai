"""Lists of ten books: how to make them from scores, what they are worth, how to test them."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.sparse import csr_array

from data import Ratings

type Array = np.ndarray
# takes some readers and gives a row of scores for each of them
type Score = Callable[[Array], Array]

LENGTH = 10
GAIN = 1 / np.log2(np.arange(2, LENGTH + 2))  # what a hit is worth at places 1 to 10


@dataclass(frozen=True)
class Test:
    """What is known, who gets a list, and which of the hidden books these readers liked."""

    hide: Array  # which of all ratings are hidden
    known: Ratings
    seen: csr_array
    readers: Array
    liked: csr_array


def hidden(ratings: Ratings, hide: Array) -> Test:
    """Readers take part if five of their books are known and one that they liked is hidden."""
    known, rest = ratings.where(~hide), ratings.where(hide)
    seen, liked = known.matrix(), rest.where(rest.stars >= 4).matrix()
    ready = (np.diff(seen.indptr) >= 5) & (np.diff(liked.indptr) > 0)
    return Test(hide, known, seen, np.flatnonzero(ready), liked)


def at_random(ratings: Ratings, share: float = 0.1, seed: int = 0) -> Test:
    """The usual test: every rating is hidden with the same probability."""
    return hidden(ratings, np.random.default_rng(seed).random(len(ratings)) < share)


def last_of_each(ratings: Ratings, share: float = 0.1) -> Test:
    """Hides the last ratings of every reader, whenever that was."""
    rows = pd.Series(ratings.user).groupby(ratings.user)
    place, count = rows.cumcount().to_numpy(), rows.transform("size").to_numpy()
    return hidden(ratings, place >= (1 - share) * count)


def after(ratings: Ratings, moment: float, until: float = 1.0) -> Test:
    """Hides everything after one moment, for everybody."""
    window = ratings.part(0, until)
    return hidden(window, np.arange(len(window)) >= round(moment * len(ratings)))


def best(score: Score, test: Test, length: int = LENGTH) -> Array:
    """For every reader the unknown books with the highest scores, the best one first."""
    lists = []
    for start in range(0, len(test.readers), 1000):
        readers = test.readers[start : start + 1000]
        scores = np.array(score(readers), dtype=np.float32)
        seen = test.seen[readers]
        scores[
            np.repeat(np.arange(len(readers)), np.diff(seen.indptr)), seen.indices
        ] = -np.inf
        top = np.argpartition(-scores, length, axis=1)[:, :length]
        order = np.argsort(-np.take_along_axis(scores, top, 1), axis=1, kind="stable")
        lists.append(np.take_along_axis(top, order, 1))
    return np.concatenate(lists)


def found(lists: Array, test: Test) -> Array:
    """Which entries of the lists the readers did like."""
    liked = test.liked[np.repeat(test.readers, lists.shape[1]), lists.ravel()]
    return np.asarray(liked).reshape(lists.shape) > 0


def ndcg(lists: Array, test: Test) -> Array:
    """Hits, worth less at every further place, in units of the best possible list."""
    possible = np.minimum(np.diff(test.liked.indptr)[test.readers], LENGTH)
    return found(lists[:, :LENGTH], test) @ GAIN / np.cumsum(GAIN)[possible - 1]


def summary(lists: Array, test: Test) -> str:
    """NDCG, hits per list, and how many different books appear at all."""
    hits = found(lists[:, :LENGTH], test).sum(1).mean()
    shown = len(np.unique(lists[:, :LENGTH]))
    return f"NDCG {ndcg(lists, test).mean():.4f}   hits {hits:.2f}   books shown {shown:6,}"
