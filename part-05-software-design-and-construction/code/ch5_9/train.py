"""How long does a finished change wait until it is with the guests? A game with dice.

Every team finishes two changes a day. To bring something to the guests takes 20 minutes: all
tests, the delivery, and a look at the numbers. One change in twenty is broken. Then everything
has to come back, this takes the same time once more, and the team needs an hour for the repair."""

import random
from collections.abc import Callable
from heapq import heapify, heappop, heappush
from math import inf
from statistics import mean
from typing import NamedTuple

DAY, DAYS = 480, 250  # minutes of work, and days of work in a year
TRACK, REPAIR, BROKEN = 20, 60, 0.05
TOO_LONG = 2 * DAY


class Change(NamedTuple):
    waits_since: float
    ready: float  # this stays the same, even if it has to come back
    broken: bool


type Plan = Callable[[int, random.Random], list[float]]


def year(teams: int, dice: random.Random) -> list[Change]:
    times = [dice.uniform(0, DAY * DAYS) for _ in range(teams * 2 * DAYS)]
    changes = [Change(time, time, dice.random() < BROKEN) for time in times]
    heapify(changes)
    return changes


def one_track(teams: int, dice: random.Random, *, seats: float) -> list[float]:
    """One track for everybody. How many changes may travel together?"""
    waiting, clock, waits = year(teams, dice), 0.0, []
    while waiting:
        clock = max(clock, waiting[0].waits_since)
        if clock - waiting[0].ready > TOO_LONG:
            return [inf]  # somebody has been waiting for two days, so we stop the game
        train: list[Change] = []
        while waiting and waiting[0].waits_since <= clock and len(train) < seats:
            train.append(heappop(waiting))
        clock += TRACK
        if not any(change.broken for change in train):
            waits += [clock - change.ready for change in train]
            continue
        clock += TRACK  # everybody has to get off, and most of them have to wait again
        for change in train:
            since = clock + REPAIR if change.broken else clock
            heappush(waiting, Change(since, change.ready, broken=False))
    return waits


def one_by_one(teams: int, dice: random.Random) -> list[float]:
    return one_track(teams, dice, seats=1)


def one_train(teams: int, dice: random.Random) -> list[float]:
    """Whoever is waiting gets on the same train."""
    return one_track(teams, dice, seats=inf)


def own_tracks(teams: int, dice: random.Random) -> list[float]:
    """A track for every team."""
    return [wait for _ in range(teams) for wait in one_by_one(1, dice)]


PLANS: dict[str, Plan] = {
    "one by one": one_by_one,
    "one train": one_train,
    "own tracks": own_tracks,
}


def main() -> None:
    print("teams" + "".join(f"{name:>14}" for name in PLANS) + "   minutes on average")
    for teams in (1, 2, 5, 8, 10, 12, 20, 50, 100, 150, 200):
        cells = []
        for plan in PLANS.values():
            wait = mean(plan(teams, random.Random(59)))
            cells.append(f"{wait:14.0f}" if wait < inf else f"{'over 2 days':>14}")
        print(f"{teams:5}{''.join(cells)}")


if __name__ == "__main__":
    main()
