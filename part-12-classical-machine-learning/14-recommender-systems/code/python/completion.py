"""How many entries of a matrix of low rank must be known to fill in the others?"""

import csv
from pathlib import Path

import numpy as np

type Array = np.ndarray

RANK, RUNS = 3, 40


def fill(known: Array, table: Array, start: float, rng: np.random.Generator) -> Array:
    """Alternating least squares for all rows at once, with a penalty that shrinks."""
    columns = rng.normal(size=(table.shape[1], RANK))

    def best(mask: Array, values: Array, fixed: Array, penalty: float) -> Array:
        pairs = (fixed[:, :, None] * fixed[:, None, :]).reshape(len(fixed), -1)
        systems = (mask @ pairs).reshape(len(mask), RANK, RANK) + penalty * np.eye(RANK)
        return np.linalg.solve(systems, ((mask * values) @ fixed)[:, :, None])[:, :, 0]

    for sweep in range(500):
        penalty = max(start * 0.95**sweep, 1e-9)
        rows = best(known, table, columns, penalty)
        columns = best(known.T, table.T, rows, penalty)
        if np.abs(known * (rows @ columns.T - table)).max() < 1e-6:
            break
    return rows @ columns.T


def main() -> None:
    ratios = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0)
    output = []
    print(
        f"Matrices of rank {RANK}, {RUNS} each: how often every hidden entry is found to within 0.01"
    )
    print(
        f"  {'known entries / unknown numbers':42s}"
        + "".join(f"{x:7.2f}" for x in ratios)
    )
    for n in (50, 100, 200, 400):
        numbers = RANK * (2 * n - RANK)
        shares: dict[str, list[float]] = {
            "possible": [],
            "penalty shrinks": [],
            "no penalty": [],
        }
        for ratio in ratios:
            wins = dict.fromkeys(shares, 0)
            for seed in range(RUNS):
                rng = np.random.default_rng([n, seed])
                table = rng.normal(size=(n, RANK)) @ rng.normal(size=(RANK, n))
                entries = np.zeros(n * n)
                entries[rng.permutation(n * n)[: round(ratio * numbers)]] = 1
                known = entries.reshape(n, n)
                # with fewer known entries than its rank, a row or a column stays open
                wins["possible"] += bool(
                    min(known.sum(0).min(), known.sum(1).min()) >= RANK
                )
                for name, start in (("penalty shrinks", 10.0), ("no penalty", 0.0)):
                    if name == "no penalty" and n > 100:
                        continue
                    gap = np.abs(fill(known, table, start, rng) - table).max()
                    wins[name] += bool(gap < 0.01)
            for name, line in shares.items():
                line.append(wins[name] / RUNS)
            output.append([n, ratio, *(wins[name] / RUNS for name in list(shares)[:2])])
        print(f"  {n} x {n}, {numbers:,} numbers = {numbers / n**2:.1%} of the entries")
        for name, line in shares.items():
            if name != "no penalty" or n <= 100:
                print(
                    f"    {name:40s}" + "".join(f"{x:7.0%}" for x in line), flush=True
                )
    with open(Path(__file__).with_name("completion.csv"), "w", newline="") as file:
        csv.writer(file).writerows([["size", "ratio", "possible", "found"], *output])


if __name__ == "__main__":
    main()
