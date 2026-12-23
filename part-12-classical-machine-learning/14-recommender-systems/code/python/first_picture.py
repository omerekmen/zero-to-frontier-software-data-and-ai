"""A map of books, drawn from nothing but the lists of who has rated what."""

import csv
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.manifold import TSNE
from threadpoolctl import threadpool_limits

from choices import factorize
from data import BOOKS, books, fetch, ratings

type Array = np.ndarray

SHOWN = 1500
GENRES = {
    "Fantasy": ["fantasy", "paranormal", "urban-fantasy", "magic", "epic-fantasy"],
    "Science fiction": [
        "science-fiction",
        "sci-fi",
        "scifi",
        "sci-fi-fantasy",
        "dystopian",
    ],
    "Crime and thrillers": [
        "mystery",
        "thriller",
        "crime",
        "mysteries",
        "thrillers",
        "suspense",
    ],
    "Romance": ["romance", "contemporary-romance", "chick-lit", "historical-romance"],
    "Classics": ["classics", "classic", "classic-literature", "literature"],
    "Children and young people": [
        "children",
        "childrens",
        "picture-books",
        "kids",
        "middle-grade",
    ],
    "Facts and lives": [
        "non-fiction",
        "nonfiction",
        "history",
        "biography",
        "memoir",
        "business",
    ],
    "Comics": ["comics", "graphic-novels", "graphic-novel", "manga", "comic"],
}


def genres() -> Array:
    """For every book the genre whose shelves it stands on most often. Used only for colours."""
    table = pd.read_csv(fetch("book_tags.csv"))
    ids = pd.read_csv(fetch("books.csv")).set_index("goodreads_book_id")["book_id"] - 1
    names = pd.read_csv(fetch("tags.csv")).set_index("tag_id")["tag_name"]
    table["book"], table["name"] = (
        table["goodreads_book_id"].map(ids),
        table["tag_id"].map(names),
    )
    count = np.zeros((BOOKS, len(GENRES)))
    for column, shelves in enumerate(GENRES.values()):
        part = table[table["name"].isin(shelves)]
        np.add.at(
            count[:, column], part["book"].to_numpy(int), part["count"].to_numpy(float)
        )
    return count.argmax(1)


def main() -> None:
    everything = ratings()
    with threadpool_limits(1):
        _, vectors = factorize(everything.matrix(), k=64)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    genre, title = genres(), books()["title"]
    popular = np.argsort(-np.bincount(everything.book, minlength=BOOKS))[:SHOWN]
    close = vectors[popular] @ vectors[popular].T
    np.fill_diagonal(close, -1)
    nearest = np.argsort(-close, axis=1)
    same = genre[popular][nearest[:, :10]] == genre[popular][:, None]
    share = np.bincount(genre[popular]) / SHOWN
    print(
        f"The ten nearest of {SHOWN:,} books have the same genre in {same.mean():.0%} of the cases"
    )
    print(f"  by chance: {(share**2).sum():.0%}")
    for wanted in (
        "The Hobbit",
        "Pride and Prejudice",
        "Steve Jobs",
        "Gone Girl",
        "Twilight",
    ):
        row = int(np.flatnonzero(title[popular].str.startswith(wanted))[0])
        names = [title[popular[i]].split(" (")[0] for i in nearest[row, :4]]
        print(f"  {title[popular[row]].split(' (')[0]}: {'; '.join(names)}")
    place = TSNE(
        metric="cosine", perplexity=30, init="random", random_state=0
    ).fit_transform(vectors[popular])
    names = list(GENRES)
    with open(Path(__file__).with_name("first_picture.csv"), "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["title", "genre", "x", "y"])
        for i, book in enumerate(popular):
            writer.writerow(
                [
                    title[book],
                    names[genre[book]],
                    f"{place[i, 0]:.2f}",
                    f"{place[i, 1]:.2f}",
                ]
            )
    print(
        "Books per genre:",
        ", ".join(f"{n} {round(s * SHOWN)}" for n, s in zip(names, share)),
    )


if __name__ == "__main__":
    main()
