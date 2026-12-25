"""One door, and every guest gets the answers that he has known since his first day.

Inside, there is only the newest form. For every change that could hurt somebody, there is one
small function that takes it back."""

import json
from collections.abc import Callable
from typing import Any

type Json = dict[str, Any]

NEWEST: Json = {
    "number": "17",
    "price": {"amount": 525, "currency": "EUR"},
    "drivers": [{"name": "Ben"}, {"name": "Eva"}],
}


def one_driver(ride: Json) -> Json:
    """2027-09-01: on long rides, two drivers take turns."""
    drivers = ride.pop("drivers")
    return {**ride, "driver": drivers[0] if drivers else None}


def only_cents(ride: Json) -> Json:
    """2027-03-01: Rides opens in a country with another money."""
    price = ride.pop("price")
    return {**ride, "cents": price["amount"]}


BACK: dict[str, Callable[[Json], Json]] = {
    "2027-09-01": one_driver,
    "2027-03-01": only_cents,
}


def answer(version: str) -> Json:
    ride = dict(NEWEST)
    for day in sorted(BACK, reverse=True):
        if version < day:  # this guest came before the change
            ride = BACK[day](ride)
    return ride


def main() -> None:
    for version in ("2026-12-01", "2027-03-01", "2027-09-01"):
        print(f"since {version}  {json.dumps(answer(version))}")


if __name__ == "__main__":
    main()
