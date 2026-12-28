"""How often should a team look whether it is still on the right way?"""

import random
from math import exp, sqrt


def loss(every: float, look: float, turn: float) -> float:
    """The lost part of the time: for the looking, and for work after a wrong turn."""
    good = turn * (1 - exp(-every / turn))  # until somebody takes a wrong turn
    return (look + every - good) / every


def rule(look: float, turn: float) -> float:
    """The square root of chapter 5.6, for a whole team."""
    return sqrt(2 * look * turn)


def dice(every: float, look: float, turn: float, rounds: int = 100_000) -> float:
    rng = random.Random(512)
    lost = sum(
        look + max(0.0, every - rng.expovariate(1 / turn)) for _ in range(rounds)
    )
    return lost / (rounds * every)


# minutes for one look, and minutes until the next wrong turn, on average
DAY = 8 * 60
WAYS = {
    "the tests, while we write": (1, 60),
    "bringing both parts together": (15, 5 * DAY),
    "showing it to the hotel": (DAY / 2, 20 * DAY),
}


def span(minutes: float) -> str:
    if minutes < 120:
        return f"{minutes:.0f} minutes"
    return f"{minutes / 60:.1f} hours" if minutes < DAY else f"{minutes / DAY:.1f} days"


def main() -> None:
    print(f"{'':30}   look every    lost    if we look four times less often")
    for name, (look, turn) in WAYS.items():
        best = rule(look, turn)
        now, rare = loss(best, look, turn), loss(4 * best, look, turn)
        print(f"{name:30}{span(best):>13}{now:8.0%}{rare:14.0%}")


if __name__ == "__main__":
    main()
