"""Predicting stars: what the reader and the book explain, and what their match adds."""

import numpy as np
from threadpoolctl import threadpool_limits

from data import BOOKS, USERS, Ratings, books, ratings
from lists import after, at_random
from stars import Stars, fit_offsets, fit_vectors

type Array = np.ndarray


def error(prediction: Array, truth: Array) -> float:
    """Root mean squared error, with predictions kept between 1 and 5."""
    return float(np.sqrt(np.mean((np.clip(prediction, 1, 5) - truth) ** 2)))


def means(known: Ratings) -> tuple[Stars, Stars]:
    """The mean of every book, and the mean of every reader."""
    mean, none = float(known.stars.mean()), np.zeros((1, 1))
    sums = np.bincount(known.book, known.stars - mean, BOOKS)
    book = sums / np.maximum(np.bincount(known.book, minlength=BOOKS), 1)
    sums = np.bincount(known.user, known.stars - mean, USERS)
    reader = sums / np.maximum(np.bincount(known.user, minlength=USERS), 1)
    no_match = np.repeat(none, USERS, 0), np.repeat(none, BOOKS, 0)
    return (
        Stars(mean, np.zeros(USERS), book, *no_match),
        Stars(mean, reader, np.zeros(BOOKS), *no_match),
    )


def main() -> None:
    everything = ratings()
    tests = {
        "Hidden at random": (at_random(everything), 30.0),
        "All after one moment": (after(everything, 0.9), 50.0),
    }
    for name, (test, penalty) in tests.items():
        known, rest = test.known, everything.where(test.hide)
        old = np.isin(rest.user, known.user) & np.isin(rest.book, known.book)
        rest = rest.where(old)
        by_book, by_reader = means(known)
        with threadpool_limits(1):
            models = {
                "Mean of the book": by_book,
                "Mean of the reader": by_reader,
                "Offsets of reader and book": fit_offsets(known),
                "Offsets and vectors": fit_vectors(known, 32, penalty),
            }
        print(f"{name}: {len(rest):,} ratings of known readers and books")
        base = error(np.full(len(rest), known.stars.mean()), rest.stars)
        print(f"  {'Mean of all ratings':30s}{base:.4f}")
        for model, fitted in models.items():
            value = error(fitted.predict(rest.user, rest.book), rest.stars)
            print(
                f"  {model:30s}{value:.4f}   variance explained {1 - value**2 / base**2:.1%}"
            )
    offsets = fit_offsets(everything).book
    count, title = np.bincount(everything.book, minlength=BOOKS), books()["title"]
    print(f"Books with the highest offsets (median: {np.median(count):.0f} ratings)")
    for book in np.argsort(-offsets)[:8]:
        print(f"  {offsets[book]:+.2f}  {count[book]:6,} ratings  {title[book]}")


if __name__ == "__main__":
    main()
