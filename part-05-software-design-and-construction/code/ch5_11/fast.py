"""10,000 guests ask for a price. Is the app fast? It depends on how you ask."""

import random
from statistics import fmean

GUESTS = 10_000
SLEEPING = 0.02  # so often, the map has fallen asleep, and has to be woken up first


def friday(seed: int = 5) -> list[float]:
    """How long every guest has waited, in milliseconds, the shortest first."""
    dice = random.Random(seed)
    return sorted(
        dice.uniform(1_500, 5_000)
        if dice.random() < SLEEPING
        else dice.lognormvariate(5.1, 0.35)
        for _ in range(GUESTS)
    )


def of_100(waits: list[float], share: int) -> float:
    """So long do this many of 100 guests wait, at most."""
    return waits[round(len(waits) * share / 100) - 1]


def main() -> None:
    waits = friday()
    slow = sum(wait > 800 for wait in waits)
    print(f"{GUESTS:,} guests ask for a price")
    print(f"  on average, they wait for     {fmean(waits):5,.0f} milliseconds")
    for share in (50, 90, 99):
        print(f"  {share} of 100 wait for at most   {of_100(waits, share):5,.0f}")
    print(f"  and {slow} of them wait for more than 800\n")
    for wish, true in (
        ("The app must be fast.", None),
        ("On average, the price comes within 300 milliseconds.", fmean(waits) <= 300),
        (
            "For 99 of 100 guests, it comes within 800 milliseconds.",
            of_100(waits, 99) <= 800,
        ),
    ):
        print(f"{wish:57}{'?' if true is None else 'yes' if true else 'no'}")


if __name__ == "__main__":
    main()
