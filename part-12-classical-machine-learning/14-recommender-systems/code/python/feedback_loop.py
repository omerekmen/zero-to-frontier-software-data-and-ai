"""A system that learns from the lists it has made itself. A world with known truth: 2,000
readers, 500 books, lists of ten every week."""

import csv
from pathlib import Path

import numpy as np

type Array = np.ndarray

READERS, BOOKS, PLACES, WEEKS, K = 2000, 500, 10, 60, 5


def world(rng: np.random.Generator) -> Array:
    """The probability that a reader who is shown a book picks it."""
    match = rng.normal(size=(READERS, K)) @ rng.normal(size=(BOOKS, K)).T
    return 1 / (1 + np.exp(3.0 - 0.7 * match - rng.normal(0, 0.5, BOOKS)))


def factorize(
    weight: Array, target: Array, books: Array, penalty: float = 3.0
) -> tuple[Array, Array]:
    """Two sweeps of weighted alternating least squares, starting from the last week's books."""
    identity = penalty * np.eye(books.shape[1])

    def best(w: Array, y: Array, fixed: Array) -> Array:
        pairs = (fixed[:, :, None] * fixed[:, None, :]).reshape(len(fixed), -1)
        systems = (w @ pairs).reshape(len(w), *identity.shape) + identity
        return np.linalg.solve(systems, ((w * y) @ fixed)[:, :, None])[:, :, 0]

    for _ in range(2):
        readers = best(weight, target, books)
        books = best(weight.T, target.T, readers)
    return readers, books


def run(system: str, truth: Array, seed: int) -> tuple[Array, Array, Array]:
    """Week by week: the mean probability of a pick on the whole list and on its first nine
    places, and the number of books that fill 80% of all places."""
    rng = np.random.default_rng(seed)
    shown, picked = np.zeros_like(truth), np.zeros_like(truth)
    books = rng.normal(0, 0.1, (BOOKS, K + 1))
    quality, chosen, breadth = [], [], []
    rows = np.arange(READERS)[:, None]
    for week in range(WEEKS):
        if system == "by chance" or week == 0:
            score = rng.random(truth.shape)
        elif system == "the truth":
            score = truth
        elif system == "picks only":  # everything that was not picked counts as a no
            readers, books = factorize(
                np.where(picked > 0, picked, 0.05), picked > 0, books
            )
            score = readers @ books.T
        else:  # a no is a book that was shown and not picked
            mean = picked.sum() / shown.sum()
            rate = picked / np.maximum(shown, 1) - mean
            readers, books = factorize(shown, rate, books)
            score = readers @ books.T
        lists = np.argpartition(-score, PLACES, axis=1)[:, :PLACES]
        if system == "one place by chance":
            lists[:, -1] = rng.integers(BOOKS, size=READERS)
        chance = truth[rows, lists]
        chosen.append(chance[:, :-1].mean())
        np.add.at(shown, (rows, lists), 1)
        np.add.at(picked, (rows, lists), rng.random(lists.shape) < chance)
        quality.append(chance.mean())
        showings = np.sort(np.bincount(lists.ravel(), minlength=BOOKS))[::-1]
        breadth.append(
            int(np.searchsorted(np.cumsum(showings), 0.8 * showings.sum())) + 1
        )
    return np.array(quality), np.array(chosen), np.array(breadth)


def main() -> None:
    systems = [
        "the truth",
        "one place by chance",
        "picks and showings",
        "picks only",
        "by chance",
    ]
    rows = []
    print("Share of picks among the books shown, mean of five worlds")
    print(
        f"  {'learns from':22s}{'week 2':>8s}{'week 5':>8s}{'week 20':>8s}{'week 60':>8s}   books that fill 80% of the places"
    )
    for system in systems:
        runs = [run(system, world(np.random.default_rng(100 + s)), s) for s in range(5)]
        quality, chosen, breadth = (
            np.mean([r[i] for r in runs], axis=0) for i in range(3)
        )
        print(
            f"  {system:22s}"
            + "".join(f"{quality[w - 1]:8.1%}" for w in (2, 5, 20, 60)),
            end="",
        )
        print(f"   {breadth[-1]:5.0f}")
        if system == "one place by chance":
            print(f"    its other nine places in week 60: {chosen[-1]:.1%}")
        rows += [[system, w + 1, f"{quality[w]:.4f}"] for w in range(1, WEEKS)]
    with open(Path(__file__).with_name("feedback_loop.csv"), "w", newline="") as file:
        csv.writer(file).writerows([["system", "week", "picks"], *rows])


if __name__ == "__main__":
    main()
