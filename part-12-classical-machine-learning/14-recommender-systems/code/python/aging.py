"""How fast does a model get old? Learned up to an earlier moment, used today."""

import csv
from pathlib import Path

import numpy as np

import next_books
from data import BOOKS, ratings
from lists import after, best, found, ndcg
from new_readers import from_books


def main() -> None:
    everything = ratings()
    test = after(everything, 0.9)
    print("The lists are always made with everything that is known of the reader today")
    rows = []
    for moment in (0.9, 0.89, 0.88, 0.86, 0.84, 0.8, 0.7, 0.6, 0.5):
        model = next_books.fit(everything.part(0, moment))
        lists = best(from_books(model, test.seen), test)
        value, hits = ndcg(lists, test).mean(), found(lists, test).sum(1).mean()
        old = np.bincount(everything.part(0, moment).book, minlength=BOOKS) < 20
        young = old[everything.part(0.9, 1).book].mean()
        print(
            f"  learned up to {moment:4.0%}   NDCG {value:.4f}   hits {hits:.2f}",
            end="",
        )
        print(f"   later ratings of books it hardly knows: {young:.1%}", flush=True)
        rows.append([f"{0.9 - moment:.2f}", f"{value:.4f}", f"{young:.4f}"])
    with open(Path(__file__).with_name("aging.csv"), "w", newline="") as file:
        csv.writer(file).writerows([["age", "ndcg", "unknown"], *rows])


if __name__ == "__main__":
    main()
