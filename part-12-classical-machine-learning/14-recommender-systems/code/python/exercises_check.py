"""The numbers in the answer sketches."""

import numpy as np
from scipy.sparse import csr_array
from scipy.stats import binom

import next_books
from data import ratings
from ease import item_weights
from lists import Score, after, at_random, best, ndcg

type Array = np.ndarray


def product(table: csr_array, weights: Array | csr_array) -> Score:
    if isinstance(weights, np.ndarray):
        return lambda readers: table[readers] @ weights
    return lambda readers: (table[readers] @ weights).toarray()


def by_hand() -> None:
    print("4. cosines:", 60 / np.sqrt(100 * 400), 100 / np.sqrt(100 * 10_000))
    gain = 1 / np.log2(np.arange(2, 12))
    ideal = gain[:3].sum()
    print(f"5. {(gain[0] + gain[4]) / ideal:.3f} and {(gain[1] + gain[2]) / ideal:.3f}")
    q = np.array([[1.0, 0], [1, 1], [0, 1]])
    system = q[:2].T @ q[:2] + 0.5 * q.T @ q + 0.5 * np.eye(2)
    p = np.linalg.solve(system, q[:2].sum(0))
    print(f"6. system {system.tolist()}, p = {p.round(3)}, scores {(q @ p).round(3)}")
    print(f"7. ratings until 90% of the mean count, penalty 5: {5 * 0.9 / 0.1:.0f}")
    print(f"10. loss of the swap: {(0.3 - 0.2) * (gain[0] - gain[1]):.4f}")
    for place in (101, 1001):
        chance = binom.cdf(9, 100, (place - 1) / 10_000)
        print(f"11. place {place:,}: among the best ten with a chance of {chance:.1%}")
    for looked in (1.0, 0.05):
        clicks = looked * 0.1
        needed = clicks * (1 - clicks) / looked**2 / 0.01**2
        print(f"12. looked at by {looked:.0%}: {needed:,.0f} showings")
    memory, hours = 200_000**2 * 4 / 1e9, 12 * 20**3 / 3600
    print(f"13. item regression: {memory:.0f} GB, {hours:.0f} hours; ", end="")
    print(f"factors, k = 64: {5_200_000 * 64 * 4 / 1e9:.2f} GB")
    for codes in (3, 4):
        shared = 1 - np.exp(-1e7 / 256.0**codes)
        print(
            f"16. {codes} codes: {256**codes:,} names, {shared:.2%} of the items share one"
        )


def neighbours() -> None:
    test = at_random(ratings())
    common = (test.seen.T @ test.seen).toarray()
    size = np.maximum(common.diagonal(), 1)
    np.fill_diagonal(common, 0)
    print("9. neighbours, the 20 closest ones of every book")
    ways = {
        "common readers": common,
        "divided by the readers of the other book": common / size,
        "divided by the root of both": common / np.sqrt(np.outer(size, size)),
    }
    for name, close in ways.items():
        least = np.partition(close, -20, axis=1)[:, -20, None]
        kept = csr_array(np.where(close >= least, close, 0).astype(np.float32))
        value = ndcg(best(product(test.seen, kept.T.tocsr()), test), test).mean()
        print(f"   {name:42s}NDCG {value:.4f}", flush=True)


def recent() -> None:
    everything = ratings()
    test = after(everything, 0.9)
    liked = next_books.fit(test.known)
    lists = best(lambda readers: liked(test.seen[readers]), test)
    print(f"17. next books, target liked books:  NDCG {ndcg(lists, test).mean():.4f}")
    five = everything.stars.copy()
    five[:] = 5
    same = type(everything)(everything.user, everything.book, five).part(0, 0.9)
    rated = next_books.fit(same)
    lists = best(lambda readers: rated(test.seen[readers]), test)
    print(f"    next books, target all ratings:  NDCG {ndcg(lists, test).mean():.4f}")
    for share in (1.0, 0.5, 0.25, 0.1):
        part = test.known.part(1 - share, 1).matrix()
        weights = item_weights(part, 300.0)
        value = ndcg(best(product(test.seen, weights), test), test).mean()
        print(
            f"18. item regression, newest {share:4.0%}:  NDCG {value:.4f}", flush=True
        )


if __name__ == "__main__":
    by_hand()
    neighbours()
    recent()
