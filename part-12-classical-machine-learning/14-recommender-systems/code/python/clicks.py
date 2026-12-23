"""Clicks tell what was seen as much as what was liked. Learning the true order from them."""

import csv
from pathlib import Path

import numpy as np

type Array = np.ndarray

BOOKS = 30


def ndcg(order: Array, appeal: Array) -> float:
    gain = 1 / np.log2(np.arange(2, 12))
    return float(appeal[order[:10]] @ gain / (np.sort(appeal)[::-1][:10] @ gain))


def simulate(
    rng: np.random.Generator, visits: int, shuffled: float
) -> tuple[float, float, float]:
    """An old list is shown in a fixed order; a few visitors get a shuffled one."""
    appeal = rng.beta(1, 6, BOOKS)
    looked = 1 / np.arange(1, BOOKS + 1)  # how many visitors look at each place
    old = np.argsort(-(appeal + rng.normal(0, 0.15, BOOKS)))  # not bad, not good
    place = np.empty(BOOKS, int)
    place[old] = np.arange(BOOKS)
    fixed = round(visits * (1 - shuffled))
    clicks = rng.binomial(fixed, looked[place] * appeal)
    # visitors with a shuffled list: which place was clicked, whatever stood there
    at_place = rng.binomial(visits - fixed, looked * appeal.mean())
    estimate = (at_place + 0.5) / (at_place[0] + 0.5)
    raw, corrected = np.argsort(-clicks), np.argsort(-clicks / estimate[place])
    return ndcg(old, appeal), ndcg(raw, appeal), ndcg(corrected, appeal)


def main() -> None:
    rng = np.random.default_rng(0)
    print("NDCG of the order learned from clicks, mean of 2,000 worlds")
    print(f"  {'visits':>10s}{'old list':>10s}{'by clicks':>11s}{'corrected':>11s}")
    rows = []
    for visits in (1000, 3000, 10_000, 30_000, 100_000, 1_000_000):
        old, raw, corrected = np.mean(
            [simulate(rng, visits, 0.05) for _ in range(2000)], axis=0
        )
        print(f"  {visits:10,}{old:10.3f}{raw:11.3f}{corrected:11.3f}")
        rows.append([visits, *(f"{v:.4f}" for v in (old, raw, corrected))])
    with open(Path(__file__).with_name("clicks.csv"), "w", newline="") as file:
        csv.writer(file).writerows([["visits", "old", "by_clicks", "corrected"], *rows])


if __name__ == "__main__":
    main()
