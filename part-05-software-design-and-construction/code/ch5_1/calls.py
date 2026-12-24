"""What does it cost to ask a function, a method, or a closure? In nanoseconds for one call."""

from collections.abc import Callable
from functools import singledispatch
from timeit import Timer

import fatma
import oscar

TIMES = 200_000


def plain(km: int) -> int:
    return 325 + 95 * km


def new_tariff(start: int, per_km: int) -> Callable[[int], int]:
    def tariff(km: int) -> int:
        return start + per_km * km

    return tariff


class Night(oscar.City):
    """Inherits everything from the ride in the city."""


class Sunday(Night):
    """Inherits everything, too. Its method now stands two classes above."""


@singledispatch
def by_type(ride: object) -> int:
    raise TypeError(ride)


@by_type.register
def _(ride: fatma.City) -> int:
    return 325 + 95 * ride.km


NAMES = {
    "plain": plain,
    "tariff": new_tariff(325, 95),
    "ride": oscar.City(5),
    "sunday": Sunday(5),
    "price": fatma.price,
    "city": fatma.City(5),
    "by_type": by_type,
}

QUESTIONS = {
    "a function": "plain(5)",
    "a closure": "tariff(5)",
    "a method": "ride.price()",
    "an inherited method": "sunday.price()",
    "a function with match": "price(city)",
    "singledispatch": "by_type(city)",
}


def nanoseconds(questions: list[str], rounds: int = 25) -> list[float]:
    """Asks all questions in turn, again and again, and keeps the best time of each one.
    The first question is empty: it only costs the loop, and we subtract it."""
    timers = [Timer(question, globals=NAMES) for question in ("pass", *questions)]
    best = [
        min(times)
        for times in zip(
            *([timer.timeit(TIMES) for timer in timers] for _ in range(rounds)),
            strict=True,
        )
    ]
    return [(time - best[0]) / TIMES * 1e9 for time in best[1:]]


if __name__ == "__main__":
    times = nanoseconds(list(QUESTIONS.values()))
    for (name, question), time in zip(QUESTIONS.items(), times, strict=True):
        print(f"{name:<24}{question:<16}{time:>5.0f} ns")
