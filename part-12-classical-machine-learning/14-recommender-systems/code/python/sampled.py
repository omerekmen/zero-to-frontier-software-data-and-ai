"""A popular shortcut: rank the liked book among 100 random ones instead of all 10,000."""

import csv
from pathlib import Path

import numpy as np
from scipy.stats import binom
from threadpoolctl import threadpool_limits

import next_books
from choices import factorize
from data import BOOKS, ratings
from ease import item_weights
from lists import Score, Test, after
from neighbours import cosines
from three_tests import count, same_for_all

type Array = np.ndarray

SAMPLES = (100, 1000)
GAIN = 1 / np.log2(np.arange(2, 12))


def places(score: Score, test: Test) -> tuple[Array, Array]:
    """For every liked book: how many of the other unknown books score higher, and of how many."""
    above, among = [], []
    for start in range(0, len(test.readers), 1000):
        readers = test.readers[start : start + 1000]
        scores = np.array(score(readers), dtype=np.float32)
        liked, others = test.liked[readers], scores.copy()
        for table in (test.seen[readers], liked):
            rows = np.repeat(np.arange(len(readers)), np.diff(table.indptr))
            others[rows, table.indices] = -np.inf
        others.sort(axis=1)
        for row in range(len(readers)):
            books = liked.indices[liked.indptr[row] : liked.indptr[row + 1]]
            low = np.searchsorted(others[row], scores[row, books], "left")
            high = np.searchsorted(others[row], scores[row, books], "right")
            unknown = int(np.isfinite(others[row]).sum())
            above.append(BOOKS - (low + high) / 2)  # ties count half
            among.append(np.full(len(books), unknown))
    return np.concatenate(above), np.concatenate(among)


def main() -> None:
    test = after(ratings(), 0.9)
    close, weights = cosines(test.seen).T, item_weights(test.seen, 300.0)
    with threadpool_limits(1):
        readers, books = factorize(test.seen, k=64)
    model = next_books.fit(test.known)
    scores: dict[str, Score] = {
        "Bestsellers of all time": same_for_all(count(test.known, 1.0)),
        "Bestsellers of the last 1%": same_for_all(count(test.known, 0.01)),
        "Matrix factorization": lambda u: readers[u] @ books.T,
        "Neighbours": lambda u: (test.seen[u] @ close).toarray(),
        "Item regression": lambda u: test.seen[u] @ weights,
        "Next books": lambda u: model(test.seen[u]),
    }
    print(
        "One liked book among other unknown ones: NDCG at 10 places, and the chance that"
    )
    print("it stands before a random other book")
    print(f"  {'':28s}{'all books':>10s}{'1,000':>9s}{'100':>9s}{'chance':>9s}")
    rows = []
    for name, score in scores.items():
        above, among = places(score, test)
        full = np.where(above < 10, GAIN[np.minimum(above, 9).astype(int)], 0).mean()
        line = [float(full)]
        for sample in reversed(
            SAMPLES
        ):  # the number of sampled books above is binomial
            chance = binom.pmf(np.arange(10)[:, None], sample, above / among)
            line.append(float((GAIN @ chance).mean()))
        line.append(float(1 - (above / among).mean()))
        print(
            f"  {name:28s}{line[0]:10.4f}{line[1]:9.4f}{line[2]:9.4f}{line[3]:9.4f}",
            flush=True,
        )
        rows.append([name, *(f"{value:.4f}" for value in line)])
    with open(Path(__file__).with_name("sampled.csv"), "w", newline="") as file:
        csv.writer(file).writerows(
            [["model", "all", "of_1000", "of_100", "auc"], *rows]
        )


if __name__ == "__main__":
    main()
