"""How much must be known about a reader? The same readers, with only their last few books."""

import csv
from pathlib import Path

import numpy as np
from scipy.sparse import csr_array

import next_books
from data import ratings
from lists import Score, Test, after, best, found, ndcg


def from_books(model: next_books.NextBooks, table: csr_array) -> Score:
    """The scores that a model gives when it sees only this table."""
    return lambda readers: model(table[readers])


def main() -> None:
    test = after(ratings(), 0.9)
    readers = test.readers[np.diff(test.seen.indptr)[test.readers] >= 50]
    some = Test(test.hide, test.known, test.seen, readers, test.liked)
    model = next_books.fit(test.known)
    print(
        f"{len(readers):,} readers with 50 known books or more. NDCG (and hits per list) of"
    )
    print(
        "a model that learned from whole histories, and of one that learned from short ones"
    )
    rows = []
    for number in (0, 1, 2, 3, 5, 10, 20, 50, 200):
        table = test.known.latest(number).matrix()
        chosen = [model]
        if number not in (0, 200):
            chosen.append(next_books.fit(test.known, memory=number))
        results = [best(from_books(m, table), some) for m in chosen]
        quality = [ndcg(lists, some).mean() for lists in results]
        hits = [found(lists, some).sum(1).mean() for lists in results]
        line = "".join(f"   {q:.4f} ({h:.2f})" for q, h in zip(quality, hits))
        print(f"  last {number:3d} books{line}", flush=True)
        rows.append([number, f"{quality[0]:.4f}", f"{quality[-1]:.4f}"])
    with open(Path(__file__).with_name("new_readers.csv"), "w", newline="") as file:
        csv.writer(file).writerows([["books_known", "whole", "short"], *rows])


if __name__ == "__main__":
    main()
