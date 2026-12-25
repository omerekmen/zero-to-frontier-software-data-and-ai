"""Two shelves for trips. Only whole trips stand on them, and nobody can overwrite a newer one."""

import json
import sqlite3
from copy import deepcopy
from typing import Protocol

from three.driving import Trip


class SomebodyWasFaster(Exception):
    """The trip has changed since you took it. Take it again."""


class Trips(Protocol):
    """What the rest of the program knows about a shelf."""

    def add(self, number: int, trip: Trip) -> None: ...
    def get(self, number: int) -> tuple[Trip, int]: ...
    def put(self, number: int, trip: Trip, version: int) -> None: ...


class MemoryTrips:
    """For tests. It gives you a copy, as a database does."""

    def __init__(self) -> None:
        self.trips: dict[int, tuple[Trip, int]] = {}

    def add(self, number: int, trip: Trip) -> None:
        self.trips[number] = deepcopy(trip), 1

    def get(self, number: int) -> tuple[Trip, int]:
        return deepcopy(self.trips[number])

    def put(self, number: int, trip: Trip, version: int) -> None:
        if self.trips[number][1] != version:
            raise SomebodyWasFaster(number)
        self.trips[number] = deepcopy(trip), version + 1


class SqliteTrips:
    """One row for each trip, with everything that belongs to it."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        db.execute(
            "CREATE TABLE IF NOT EXISTS trips"
            " (number INTEGER PRIMARY KEY, version INTEGER, trip TEXT) STRICT"
        )

    def add(self, number: int, trip: Trip) -> None:
        with self.db:
            self.db.execute("INSERT INTO trips VALUES (?, 1, ?)", (number, pack(trip)))

    def get(self, number: int) -> tuple[Trip, int]:
        question = "SELECT trip, version FROM trips WHERE number = ?"
        text, version = self.db.execute(question, (number,)).fetchone()
        return unpack(text), version

    def put(self, number: int, trip: Trip, version: int) -> None:
        with self.db:
            changed = self.db.execute(
                "UPDATE trips SET trip = ?, version = version + 1"
                " WHERE number = ? AND version = ?",
                (pack(trip), number, version),
            ).rowcount
        if not changed:
            raise SomebodyWasFaster(number)


def pack(trip: Trip) -> str:
    return json.dumps(
        {
            "driver": trip.driver,
            "shared": trip.shared,
            "seats": trip.seats,
            "expected": sorted(trip.expected),
            "on_board": sorted(trip.on_board),
            "arrived": trip.arrived,
        }
    )


def unpack(text: str) -> Trip:
    data = json.loads(text)
    trip = Trip(data["driver"], shared=data["shared"], seats=data["seats"])
    trip.expected, trip.on_board = set(data["expected"]), set(data["on_board"])
    trip.arrived = data["arrived"]
    return trip


def book(trips: Trips, number: int, request: int) -> int:
    """Takes a seat for a guest, and begins again if somebody was faster. How many tries?"""
    tries = 0
    while True:
        tries += 1
        trip, version = trips.get(number)
        trip.take(request, shared=True)
        try:
            trips.put(number, trip, version)
        except SomebodyWasFaster:
            continue
        return tries


def main() -> None:
    db = sqlite3.connect(":memory:")
    trips = SqliteTrips(db)
    trips.add(1, Trip(17, shared=True))
    for request in (101, 102, 103):
        book(trips, 1, request)
    ana, first = trips.get(1)  # both look at the same moment
    carl, second = trips.get(1)
    ana.take(104, shared=True)
    carl.take(105, shared=True)
    trips.put(1, ana, first)
    print("Ana has a seat")
    try:
        trips.put(1, carl, second)
    except SomebodyWasFaster:
        print("Carl has to look again")
    try:
        book(trips, 1, 105)
    except Exception as no:  # noqa: BLE001
        print(f"Carl: {no}")
    print(*db.execute("SELECT * FROM trips"))


if __name__ == "__main__":
    main()
