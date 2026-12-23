"""The same models with the library implicit (Python 3.14)."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"

import time

import numpy as np
from implicit.als import AlternatingLeastSquares
from implicit.nearest_neighbours import CosineRecommender
from scipy.sparse import csr_matrix

from data import ratings
from lists import Score, at_random, best, summary


def products(model: AlternatingLeastSquares) -> Score:
    readers, books = np.array(model.user_factors), np.array(model.item_factors)
    return lambda chosen: readers[chosen] @ books.T


def main() -> None:
    test = at_random(ratings())
    table = csr_matrix(test.seen)
    print(f"Training on {len(test.known):,} ratings, two threads")
    for name, gradients in (("conjugate gradients", True), ("Cholesky", False)):
        model = AlternatingLeastSquares(
            factors=64,
            alpha=1 / 0.3,
            regularization=70.0,
            iterations=8,
            use_cg=gradients,
            num_threads=2,
            random_state=0,
        )
        start = time.perf_counter()
        model.fit(table, show_progress=False)
        seconds = time.perf_counter() - start
        lists = best(products(model), test)
        print(f"  factors, k = 64, {name:22s}{seconds:7.2f} s   {summary(lists, test)}")
    near = CosineRecommender(K=20, num_threads=2)
    start = time.perf_counter()
    near.fit(table, show_progress=False)
    print(f"  neighbours{'':29s}{time.perf_counter() - start:7.2f} s")


if __name__ == "__main__":
    main()
