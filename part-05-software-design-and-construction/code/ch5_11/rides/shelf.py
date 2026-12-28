"""All rides, in the memory. A real shelf is a database."""

from typing import NamedTuple


class Ride(NamedTuple):
    number: int
    guest: str
    start: str
    goal: str
    cents: int


RIDES: list[Ride] = []
KEYS: dict[str, int] = {}


def put(guest: str, start: str, goal: str, cents: int) -> Ride:
    RIDES.append(Ride(len(RIDES) + 1, guest, start, goal, cents))
    return RIDES[-1]


def before(number: int | None, limit: int) -> list[Ride]:
    """The newest rides below this number."""
    older = [ride for ride in RIDES if number is None or ride.number < number]
    return older[::-1][:limit]
