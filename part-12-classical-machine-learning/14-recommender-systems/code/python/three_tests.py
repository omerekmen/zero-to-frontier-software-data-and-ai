"""The same models in three tests: hide ratings at random, the last ones of every reader, or
everything after one moment."""

import csv
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from choices import factorize
from data import BOOKS, Ratings, ratings
from ease import item_weights
from features import Catalogue
from lists import (
    Score,
    Test,
    after,
    at_random,
    best,
    found,
    last_of_each,
    ndcg,
    summary,
)
from neighbours import cosines
from stars import fit_vectors

type Array = np.ndarray


def same_for_all(value: Array) -> Score:
    return lambda readers: np.tile(value, (len(readers), 1))


def count(known: Ratings, share: float) -> Array:
    """Ratings per book in the last part of what is known."""
    return np.bincount(known.book[-round(share * len(known)) :], minlength=BOOKS)


def models(test: Test, penalty: float) -> dict[str, Score]:
    close = cosines(test.seen).T
    weights = item_weights(test.seen, penalty)
    with threadpool_limits(1):  # many small systems: one thread is faster
        readers, books = factorize(test.seen, k=64)
        match = fit_vectors(test.known)
    return {
        "Highest predicted stars": lambda u: (
            match.book + match.reader_vectors[u] @ match.book_vectors.T
        ),
        "Bestsellers of all time": same_for_all(count(test.known, 1.0)),
        "Bestsellers of the last 1%": same_for_all(count(test.known, 0.01)),
        "Matrix factorization": lambda u: readers[u] @ books.T,
        "Neighbours": lambda u: (test.seen[u] @ close).toarray(),
        "Item regression": lambda u: test.seen[u] @ weights,
    }


def went_on(everything: Ratings, test: Test, lists: Array) -> tuple[float, float]:
    """How often the known part tells that the reader went on to another book of the author:
    among all books to be found, and among those that were found."""
    author = Catalogue.load().author
    rows = np.arange(len(everything))
    key = (
        everything.user.astype(np.int64) * (author.max() + 1) + author[everything.book]
    )
    last_known = pd.Series(rows[~test.hide]).groupby(key[~test.hide]).max()
    target = (
        test.hide & (everything.stars >= 4) & np.isin(everything.user, test.readers)
    )
    later = last_known.reindex(key[target]).to_numpy() > rows[target]
    pairs = everything.user.astype(np.int64) * BOOKS + everything.book
    listed = (
        np.repeat(test.readers, lists.shape[1]).astype(np.int64) * BOOKS + lists.ravel()
    )
    hit = np.isin(pairs[target], listed)
    return float(later.mean()), float(later[hit].mean())


def main() -> None:
    everything = ratings()
    tests = {
        "at random": (at_random(everything), 100.0),
        "the last of each reader": (last_of_each(everything), 300.0),
        "all after one moment": (after(everything, 0.9), 300.0),
    }
    rows = []
    for name, (test, penalty) in tests.items():
        liked = np.diff(test.liked.indptr)[test.readers]
        print(
            f"Hidden: {name}. {len(test.readers):,} readers, {liked.mean():.1f} liked books each"
        )
        for model, score in models(test, penalty).items():
            lists = best(score, test)
            print(f"  {model:28s}{summary(lists, test)}")
            rows.append([name, model, f"{ndcg(lists, test).mean():.4f}"])
        among_all, among_hits = went_on(everything, test, lists)
        print("  a later book of the same author is known", end=" ")
        print(
            f"for {among_all:.0%} of the hidden books and {among_hits:.0%} of the hits"
        )
        print(f"  lists with at least one hit: {found(lists, test).any(1).mean():.0%}")
    with open(Path(__file__).with_name("three_tests.csv"), "w", newline="") as file:
        csv.writer(file).writerows([["test", "model", "ndcg"], *rows])


if __name__ == "__main__":
    main()
