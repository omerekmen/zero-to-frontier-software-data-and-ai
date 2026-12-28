"""Something was left in the car. The guest would like to have it back."""

from dataclasses import dataclass
from typing import NewType

Ride = NewType("Ride", int)
Guest = NewType("Guest", int)
Day = NewType("Day", int)  # counted from the first day of the year

KEEP = 90  # days on our shelf
START, PER_KILOMETRE = 500, 110  # cents for bringing it home


@dataclass(frozen=True)
class Trip:
    ride: Ride
    guest: Guest


@dataclass(frozen=True)
class Thing:
    ride: Ride
    what: str
    found: Day
    fetched: bool


def on_the_shelf(thing: Thing, today: Day) -> bool:
    return not thing.fetched and today - thing.found < KEEP


def is_mine(trips: list[Trip], ride: Ride, guest: Guest) -> bool:
    return any(trip.ride == ride and trip.guest == guest for trip in trips)


def answer(
    trips: list[Trip], things: list[Thing], ride: Ride, guest: Guest, today: Day
) -> list[str]:
    """What this guest may see. For the rides of others, it is the same as for nothing at all."""
    if not is_mine(trips, ride, guest):
        return []
    return [
        thing.what
        for thing in things
        if thing.ride == ride and on_the_shelf(thing, today)
    ]


def days_left(thing: Thing, today: Day) -> int:
    return max(0, KEEP - (today - thing.found))


def bring_home(pieces: int, metres: int) -> int:
    """Up to three pieces cost the same. For every further one, there is one euro more."""
    return START + PER_KILOMETRE * metres // 1000 + 100 * max(0, pieces - 3)
