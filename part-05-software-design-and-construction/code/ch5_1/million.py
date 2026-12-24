"""The same evening with a million rides: does the style cost time?"""

import random
import time
from collections.abc import Callable

import fatma
import oscar
import paula
import selim

RIDES = 1_000_000


def an_evening(number: int, dice: random.Random) -> paula.Rides:
    """Rides as Paula writes them: two of three in the city, and every tenth one cancelled."""
    return [
        (
            dice.choice(("city", "city", "airport")),
            dice.randrange(1, 31),
            "cancelled" if dice.random() < 0.1 else "done",
        )
        for _ in range(number)
    ]


def for_oscar(rides: paula.Rides) -> list[oscar.Ride]:
    kinds = {"city": oscar.City, "airport": oscar.Airport}
    return [kinds[kind](km, end) for kind, km, end in rides]


def for_fatma(rides: paula.Rides) -> list[fatma.Ride]:
    return [
        fatma.City(km, end) if kind == "city" else fatma.Airport(km, end)
        for kind, km, end in rides
    ]


def race(styles: dict[str, Callable[[], int]], rounds: int = 12) -> None:
    """All styles in turn, again and again. We print the answer and the best time of each."""
    best = dict.fromkeys(styles, float("inf"))
    for _ in range(rounds):
        for name, style in styles.items():
            begin = time.perf_counter()
            style()
            best[name] = min(best[name], time.perf_counter() - begin)
    for name, style in styles.items():
        print(f"{name}  {style() / 100:>15,.2f} euros {best[name] * 1000:>5.0f} ms")


if __name__ == "__main__":
    rides = an_evening(RIDES, random.Random(51))
    objects, values, database = for_oscar(rides), for_fatma(rides), selim.store(rides)
    race(
        {
            "Paula": lambda: paula.payout(rides),
            "Oscar": lambda: oscar.payout(objects),
            "Fatma": lambda: fatma.payout(values),
            "Selim": lambda: selim.ask(database),
        }
    )
    database.close()
