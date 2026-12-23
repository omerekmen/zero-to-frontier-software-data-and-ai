"""Semantic IDs in small: a book as three numbers, such that similar books begin alike."""

import numpy as np
from sklearn.cluster import KMeans
from threadpoolctl import threadpool_limits

from choices import factorize
from data import BOOKS, books, ratings
from first_picture import genres

type Array = np.ndarray

LEVELS, SIZE = 3, 64


def code(vectors: Array) -> Array:
    """k-means on the vectors, then on what the centres leave over, and once more."""
    rest, codes = vectors.copy(), []
    for level in range(LEVELS):
        model = KMeans(SIZE, n_init=1, random_state=level).fit(rest)
        codes.append(model.labels_)
        rest = rest - model.cluster_centers_[model.labels_]
    return np.stack(codes, axis=1)


def main() -> None:
    everything = ratings()
    with threadpool_limits(1):
        _, vectors = factorize(everything.matrix(), k=64)
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    codes, genre, title = code(vectors), genres(), books()["title"]
    names, count = np.unique(codes, axis=0, return_counts=True)
    print(
        f"{BOOKS:,} books, {LEVELS} numbers from 0 to {SIZE - 1}: {SIZE**LEVELS:,} codes"
    )
    print(
        f"  {len(names):,} codes in use, {count[count == 1].sum() / BOOKS:.0%} of the books",
        end="",
    )
    print(" have one of their own")
    rng = np.random.default_rng(0)
    pairs = rng.integers(BOOKS, size=(2_000_000, 2))
    pairs = pairs[pairs[:, 0] != pairs[:, 1]]
    same = genre[pairs[:, 0]] == genre[pairs[:, 1]]
    alike = codes[pairs[:, 0]] == codes[pairs[:, 1]]
    print(f"  same genre: {same.mean():.0%} of all pairs,", end="")
    print(f" {same[alike[:, 0]].mean():.0%} with the same first number,", end="")
    print(f" {same[alike[:, 0] & alike[:, 1]].mean():.0%} with the same first two")
    for start in (
        "The Hunger Games (",
        "Catching Fire (",
        "Mockingjay (",
        "Divergent (",
        "Pride and Prejudice",
        "Jane Eyre",
        "Sense and Sensibility",
        "Steve Jobs",
    ):
        book = int(np.flatnonzero(title.str.startswith(start))[0])
        print(f"  {title[book]:58s}{' '.join(f'{c:3d}' for c in codes[book])}")


if __name__ == "__main__":
    main()
