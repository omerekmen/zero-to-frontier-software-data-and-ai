"""Looking at the lists: three invented readers, and what the best model shows to everybody."""

import numpy as np
import pandas as pd
from scipy.sparse import csr_array

import next_books
from data import BOOKS, books, ratings
from ease import item_weights
from lists import LENGTH, after, best, summary
from neighbours import cosines

type Array = np.ndarray

READERS = {
    "classics": ("Pride and Prejudice", "Jane Eyre", "Emma"),
    "a series": ("The Hunger Games (", "Divergent ("),
    "business": ("The Lean Startup", "Thinking, Fast and Slow", "Steve Jobs"),
}


def three_readers(title: pd.Series) -> None:
    short = title.str.split(r"[(:]").str[0].str.strip()
    everything = ratings()
    seen = everything.matrix()
    close, weights = cosines(seen).T.tocsr(), item_weights(seen, 300.0)
    model = next_books.fit(everything)
    for name, starts in READERS.items():
        known = [int(np.flatnonzero(title.str.startswith(s))[0]) for s in starts]
        ones = np.ones(len(known), np.float32)
        table = csr_array((ones, (0 * np.array(known), known)), shape=(1, BOOKS))
        scores = {
            "neighbours": (table @ close).toarray()[0],
            "item regression": (table @ weights)[0],
            "next books": model(table)[0],
            "  without the constant": (table @ model.weights)[0],
        }
        print(f"{name}: {'; '.join(short[known])}")
        for method, score in scores.items():
            order = [b for b in np.argsort(-score) if b not in known]
            print(f"  {method:24s}{'; '.join(short[order[:4]])}")


def with_less_of_the_constant(title: pd.Series) -> None:
    test = after(ratings(), 0.9)
    model = next_books.fit(test.known)
    print("Everything after one moment hidden. How much of the constant is counted:")
    for part in (1.0, 0.5, 0.0):

        def score(readers: Array, part: float = part) -> Array:
            return test.seen[readers] @ model.weights + part * model.base

        lists = best(score, test)
        count = np.bincount(lists.ravel(), minlength=BOOKS)
        print(f"  {part:4.0%}   {summary(lists, test)}")
        places = np.sort(count)[::-1].cumsum() / len(lists) / LENGTH
        print(f"         books that fill 80% of the places: {(places < 0.8).sum() + 1}")
        for book in np.argsort(-count)[:3]:
            share = count[book] / len(lists)
            print(f"         {title[book]} is shown to {share:.0%} of the readers")


if __name__ == "__main__":
    titles = books()["title"]
    three_readers(titles)
    with_less_of_the_constant(titles)
