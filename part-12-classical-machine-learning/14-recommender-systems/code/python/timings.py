"""What training and serving cost, from scratch and with LensKit."""

import time
import warnings
from collections.abc import Callable

import numpy as np
import pandas as pd
from lenskit.als import ImplicitMFScorer
from lenskit.data import from_interactions_df
from lenskit.knn import EASEScorer
from threadpoolctl import threadpool_limits

import next_books
from choices import factorize
from data import ratings
from ease import item_weights
from lists import after, at_random, best
from neighbours import cosines


def timed[T](name: str, work: Callable[[], T]) -> T:
    start = time.perf_counter()
    result = work()
    print(f"  {name:44s}{time.perf_counter() - start:8.2f} s", flush=True)
    return result


def main() -> None:
    warnings.filterwarnings("ignore")
    everything = ratings()
    test = at_random(everything)
    print(f"Training on {len(test.known):,} ratings, two cores")
    timed("neighbours, SciPy", lambda: cosines(test.seen))
    with threadpool_limits(1):
        readers, books = timed(
            "factors, k = 64, 8 sweeps, NumPy", lambda: factorize(test.seen, 64)
        )
    table = from_interactions_df(
        pd.DataFrame({"user_id": test.known.user, "item_id": test.known.book})
    )
    library = ImplicitMFScorer(
        embedding_size=64, epochs=8, weight=1 / 0.3, regularization=70.0
    )
    timed("factors, k = 64, 8 sweeps, LensKit", lambda: library.train(table))
    weights = timed("item regression, SciPy", lambda: item_weights(test.seen, 100.0))
    ease = EASEScorer(regularization=100)
    timed("item regression, LensKit", lambda: ease.train(table))
    later = after(everything, 0.9)
    timed("next books, SciPy", lambda: next_books.fit(later.known))

    print("Lists of ten for all 53,040 readers, one after the other in blocks of 1,000")
    timed("factors", lambda: best(lambda u: readers[u] @ books.T, test))
    timed("item regression", lambda: best(lambda u: test.seen[u] @ weights, test))
    print("One new reader with 100 books, k = 64")
    known = np.arange(0, 1000, 10)
    shared = 0.3 * books.T @ books
    start = time.perf_counter()
    for _ in range(2000):
        own = books[known]
        system = shared + own.T @ own + 9.3 * np.eye(64, dtype=np.float32)
        np.linalg.solve(system, own.sum(0))
    print(f"  {'NumPy':44s}{(time.perf_counter() - start) / 2000 * 1e6:8.0f} µs")


if __name__ == "__main__":
    main()
