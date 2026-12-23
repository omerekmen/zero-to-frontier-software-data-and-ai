"""A book that nobody has read yet: which 1,000 readers should hear of it?"""

import numpy as np
from scipy.sparse import csr_array, diags_array

import next_books
from data import BOOKS, USERS, ratings, tags
from features import Catalogue
from lists import after

type Array = np.ndarray

AUDIENCE = 1000


def profiles(table: csr_array) -> csr_array:
    """Tags, less for the common ones, every book scaled to length 1 (chapter 12.6)."""
    rare = np.log(
        BOOKS / np.maximum(np.bincount(table.indices, minlength=table.shape[1]), 1)
    )
    weighted = table.copy()
    weighted.data = np.log1p(weighted.data) * rare[weighted.indices]
    length = np.sqrt((weighted**2).sum(1))
    return csr_array(diags_array(1 / np.maximum(length, 1e-9)) @ weighted)


def main() -> None:
    test = after(ratings(), 0.9)
    seen, later = test.seen, ratings().part(0.9, 1)
    before, now = np.bincount(test.known.book, minlength=BOOKS), later.matrix().tocsc()
    ready = np.diff(seen.indptr) >= 5
    now = now[ready]
    readers_later = np.diff(now.indptr)
    new = np.flatnonzero((before == 0) & (readers_later >= 20))
    print(
        f"{len(new)} books without a rating before the moment and with 20 readers after it"
    )
    print(f"{ready.sum():,} readers with five known books or more")

    model = next_books.fit(test.known)
    author = Catalogue.load().author
    lately = np.bincount(test.known.user[-round(0.05 * 5_976_479) :], minlength=USERS)[
        ready
    ]
    close = (profiles(tags())[new] @ profiles(tags()).T).toarray()
    close[:, before == 0] = 0
    known = seen[ready]

    def share(scores: Array, book: np.integer) -> float:
        chosen = np.argsort(-scores, kind="stable")[:AUDIENCE]
        actual = now.indices[now.indptr[book] : now.indptr[book + 1]]
        return float(np.isin(actual, chosen).mean())

    results: dict[str, list[float]] = {}
    for row, book in enumerate(new):
        by_author = known @ (author == author[book]).astype(np.float32)
        nearest = np.argsort(-close[row])[:10]
        borrowed = known @ model.weights[:, nearest].sum(1) + model.base[nearest].sum()
        ways = {
            "readers of the author": by_author + 1e-4 * lately,
            "readers of the ten most similar books": borrowed,
            "both": borrowed / borrowed.std() + 3 * np.minimum(by_author, 3),
        }
        for name, scores in ways.items():
            results.setdefault(name, []).append(share(scores, book))
    print(
        f"Share of the later readers among {AUDIENCE:,} chosen ones, mean over the books"
    )
    print(f"  {'chosen by chance':40s}{AUDIENCE / ready.sum():.1%}")
    for name, shares in results.items():
        print(f"  {name:40s}{np.mean(shares):.1%}")
    has = np.array([(before[author == author[book]] > 0).any() for book in new])
    print(f"  {has.sum()} of the {len(new)} authors have an older book in the data")


if __name__ == "__main__":
    main()
