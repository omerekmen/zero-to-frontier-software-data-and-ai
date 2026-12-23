"""Always show what looks best so far: how often does the better book disappear for good?"""

import numpy as np

RUNS, STEPS = 20_000, 2000


def run(
    rng: np.random.Generator, chance: tuple[float, float], tries: int, explore: float
):
    """Two books, first shown `tries` times each. Then the one with more picks per showing."""
    p = np.array(chance)
    shown = np.full((RUNS, 2), tries, float)
    picked = rng.binomial(tries, p, (RUNS, 2)).astype(float)
    worse = np.zeros(STEPS)
    rows = np.arange(RUNS)
    for step in range(STEPS):
        rate = picked / shown + 1e-9 * rng.random((RUNS, 2))
        choice = np.where(
            rng.random(RUNS) < explore, rng.integers(2, size=RUNS), rate.argmax(1)
        )
        shown[rows, choice] += 1
        picked[rows, choice] += rng.random(RUNS) < p[choice]
        worse[step] = (choice == p.argmin()).mean()
    return worse


def main() -> None:
    rng = np.random.default_rng(0)
    print("Share of visitors who get the worse book, chances 10% and 15%")
    print(
        f"  {'first tries':>12s}{'by chance':>11s}{'visitor 100':>13s}{'visitor 2,000':>15s}"
    )
    for tries in (1, 10, 100):
        for explore in (0.0, 0.1):
            worse = run(rng, (0.10, 0.15), tries, explore)
            print(
                f"  {tries:12d}{explore:11.0%}{worse[90:110].mean():13.1%}{worse[-50:].mean():15.1%}"
            )


if __name__ == "__main__":
    main()
