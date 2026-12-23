"""What a ranker may know about a reader and a book at one moment, and nothing later."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from data import BOOKS, USERS, Ratings, books

type Array = np.ndarray

NAMES = [
    "score of the first stage",
    "place in the first list",
    "ratings in the last 1%",
    "ratings in the last 10%",
    "ratings so far",
    "mean stars",
    "time since the first rating",
    "year of publication",
    "reader: books known",
    "reader: books lately",
    "reader: mean stars",
    "author: books known",
    "author: stars given",
    "author: time since the last",
    "series: number minus last read",
    "series: time since the last",
]


@dataclass(frozen=True)
class Catalogue:
    """Author, year, and place in a series, from the title: "Mockingjay (The Hunger Games, #3)"."""

    author: Array
    year: Array
    series: Array  # -1 for books without one
    number: Array

    @staticmethod
    def load() -> Catalogue:
        table = books()
        author = table["authors"].str.split(",").str[0].str.strip()
        found = table["title"].str.extract(
            r"\(([^()]*?),? #(\d+(?:\.\d+)?)[^()]*\)\s*$"
        )
        return Catalogue(
            pd.factorize(author)[0],
            table["year"].to_numpy(),
            pd.factorize(found[0])[0],
            found[1].astype(float).to_numpy(),
        )


def history(
    known: Ratings, group: Array, value: Array, readers: Array, wanted: Array
) -> tuple[Array, Array, Array, Array]:
    """For pairs of a reader and a group of books: how many of the group the reader knows,
    their mean stars, the largest `value`, and the row of the last one."""
    inside = np.flatnonzero(group[known.book] >= 0)
    width = group.max() + 1
    keys = known.user[inside].astype(np.int64) * width + group[known.book[inside]]
    table = pd.DataFrame(
        {
            "key": keys,
            "stars": known.stars[inside],
            "value": value[known.book[inside]],
            "row": inside,
        }
    )
    sums = table.groupby("key").agg(
        count=("stars", "size"),
        stars=("stars", "mean"),
        value=("value", "max"),
        row=("row", "max"),
    )
    pairs = np.where(wanted >= 0, readers.astype(np.int64) * width + wanted, -1)
    result = sums.reindex(pairs)
    count, given, largest, last = (
        result[name].to_numpy() for name in ("count", "stars", "value", "row")
    )
    return count, given, largest, last


def features(
    known: Ratings,
    readers: Array,
    lists: Array,
    scores: Array,
    total: int,
    counted: Ratings | None = None,
) -> Array:
    """One row for every entry of every list. Times are shares of all `total` ratings.
    Books are counted in `known`, unless a careless `counted` reaches further."""
    catalogue, now = Catalogue.load(), len(known)
    who, book = np.repeat(readers, lists.shape[1]), lists.ravel()
    counted = known if counted is None else counted

    def lately(share: float) -> Array:
        rows = counted.book[len(counted) - round(share * total) :]
        return np.log1p(np.bincount(rows, minlength=BOOKS))

    count = np.bincount(counted.book, minlength=BOOKS)
    stars = np.bincount(counted.book, counted.stars, BOOKS)
    first = np.full(BOOKS, now)
    first[known.book[::-1]] = np.arange(now)[::-1]
    own = np.bincount(known.user, minlength=USERS)
    own_lately = np.bincount(known.user[now - round(0.05 * total) :], minlength=USERS)
    own_stars = np.bincount(known.user, known.stars, USERS) / np.maximum(own, 1)
    author = history(
        known, catalogue.author, catalogue.year, who, catalogue.author[book]
    )
    series = history(
        known, catalogue.series, catalogue.number, who, catalogue.series[book]
    )
    columns = [
        scores.ravel(),
        np.tile(np.arange(lists.shape[1]), len(readers)),
        lately(0.01)[book],
        lately(0.1)[book],
        np.log1p(count)[book],
        ((stars + 5 * known.stars.mean()) / (count + 5))[book],
        ((now - first) / total)[book],
        catalogue.year[book],
        own[who],
        own_lately[who],
        own_stars[who],
        np.nan_to_num(author[0]),
        author[1],
        (now - author[3]) / total,
        catalogue.number[book] - series[2],
        (now - series[3]) / total,
    ]
    return np.stack(columns, axis=1).astype(np.float32)
