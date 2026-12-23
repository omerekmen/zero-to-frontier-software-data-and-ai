"""The data of this chapter: goodbooks-10k by Zygmunt Zając (CC BY-SA 4.0), six million
ratings of 10,000 books by 53,424 readers of goodreads.com, in order of time.

Downloaded once from GitHub and checked by their SHA-256."""

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_array

type Array = np.ndarray

SOURCE = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/"
DIGESTS = {
    "ratings.csv": "1ee8a97172bd6d97",
    "books.csv": "4d21d0e043312865",
    "book_tags.csv": "8ff2f0659be9ddbe",
    "tags.csv": "87f316957564fa21",
}
USERS, BOOKS = 53_424, 10_000


@dataclass(frozen=True)
class Ratings:
    """Who rated which book with how many stars, the oldest rating first."""

    user: Array
    book: Array
    stars: Array

    def __len__(self) -> int:
        return len(self.user)

    def part(self, start: float, stop: float) -> Ratings:
        """The ratings between two moments, given as shares of all ratings."""
        rows = slice(round(start * len(self)), round(stop * len(self)))
        return Ratings(self.user[rows], self.book[rows], self.stars[rows])

    def where(self, keep: Array) -> Ratings:
        return Ratings(self.user[keep], self.book[keep], self.stars[keep])

    def latest(self, number: int) -> Ratings:
        """Only the last ratings of every reader."""
        rows = pd.Series(self.user).groupby(self.user).cumcount(ascending=False)
        return self.where(rows.to_numpy() < number)

    def matrix(self, values: Array | None = None) -> csr_array:
        """Readers in rows, books in columns; 1 for every rating unless told otherwise."""
        if values is None:
            values = np.ones(len(self), np.float32)
        x = csr_array((values, (self.user, self.book)), shape=(USERS, BOOKS))
        x.sort_indices()
        return x


def fetch(name: str) -> Path:
    """The path of a data file; downloads it into data/ on first use."""
    path = Path(__file__).parent / "data" / name
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(SOURCE + name) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest()[:16] != DIGESTS[name]:
        raise ValueError(f"{path} is not the file that this chapter used")
    return path


def ratings() -> Ratings:
    table = pd.read_csv(fetch("ratings.csv"), dtype=np.int32)
    return Ratings(
        table["user_id"].to_numpy() - 1,
        table["book_id"].to_numpy() - 1,
        table["rating"].to_numpy(np.float32),
    )


def books() -> pd.DataFrame:
    """Title, authors and year of every book, in the order of the columns of the matrix."""
    table = pd.read_csv(fetch("books.csv")).sort_values("book_id", ignore_index=True)
    return table[["title", "authors", "original_publication_year"]].rename(
        columns={"original_publication_year": "year"}
    )


def tags(least_books: int = 20) -> csr_array:
    """How often readers put each book on a shelf with a certain name: books in rows."""
    table = pd.read_csv(fetch("book_tags.csv"))
    ids = pd.read_csv(fetch("books.csv")).set_index("goodreads_book_id")["book_id"] - 1
    table["book"] = table["goodreads_book_id"].map(ids)
    table = table[table["count"] > 0].dropna()
    count = table.groupby(["book", "tag_id"])["count"].sum()
    book, tag = (count.index.get_level_values(i).to_numpy(int) for i in (0, 1))
    common = np.bincount(tag) >= least_books
    names, keep = np.cumsum(common) - 1, common[tag]
    entries = (count.to_numpy(np.float32)[keep], (book[keep], names[tag[keep]]))
    return csr_array(entries, shape=(BOOKS, common.sum()))


def main() -> None:
    everything = ratings()
    share = len(everything) / (USERS * BOOKS)
    print(
        f"{len(everything):,} ratings of {BOOKS:,} books by {USERS:,} readers:", end=""
    )
    print(f" {share:.1%} of all pairs")
    stars = np.bincount(everything.stars.astype(int))[1:] / len(everything)
    print("1 to 5 stars:", "  ".join(f"{s:.1%}" for s in stars), end="")
    print(f"   mean {everything.stars.mean():.2f}   4 or 5: {stars[3:].sum():.1%}")
    per_book = np.sort(np.bincount(everything.book, minlength=BOOKS))[::-1]
    for name, count in (("reader", np.bincount(everything.user)), ("book", per_book)):
        print(f"Ratings per {name}: {count.min():,} to {count.max():,}", end="")
        print(f", median {np.median(count):,.0f}")
    total = np.cumsum(per_book) / len(everything)
    print(
        f"Share of the ratings: top 1% of the books {total[BOOKS // 100 - 1]:.0%}",
        end="",
    )
    print(f", top 10% {total[BOOKS // 10 - 1]:.0%}", end="")
    print(f", lower half {1 - total[BOOKS // 2 - 1]:.0%}")
    print("Is the file in order of time? Books get their first ratings (1%) after")
    year = books()["year"].to_numpy()[everything.book]
    for number in (2010, 2012, 2014, 2016):
        rows = np.flatnonzero(year == number)
        start = rows[len(rows) // 100] / len(everything)
        print(f"  published in {number}: {start:.0%} of the file")


if __name__ == "__main__":
    main()
