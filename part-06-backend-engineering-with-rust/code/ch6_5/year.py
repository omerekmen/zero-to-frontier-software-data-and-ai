"""A year of Rides: a million rides, forty thousand forgotten things, and who asked for them.

The year is invented. But it is always the same one, because it comes from the same dice.

    uv run --frozen year.py postgresql://postgres:rides@127.0.0.1/postgres     fills your own database
"""

import random
import sys
from collections.abc import Iterable, Iterator
from datetime import date, timedelta
from pathlib import Path

import psycopg

from own import Line

HERE = Path(__file__).parent
GUESTS, RIDES, HOTEL = 10_000, 1_000_000, 9
NEW = 10_000  # this guest has come to the city in December
FIRST, LAST = date(2026, 1, 1), date(2026, 12, 31)
DISTRICTS = [
    *("Harbour", "Old Town", "Station", "University", "Market", "Airport", "Museum"),
    *("Castle", "Park", "Stadium", "Hospital", "Mill", "Bridge", "Garden", "Lake"),
    *("Hill", "Theatre", "Brewery", "Gate", "Field"),
]
COLOURS = ["black", "blue", "brown", "green", "grey", "red", "white", "yellow"]
NOUNS = [
    "umbrella",
    "wallet",
    "phone",
    "keys",
    "hat",
    "scarf",
    "glove",
    "coat",
    "book",
    "toy",
]
COURIERS = [("Rui", "+351 900 000 001"), ("Inês", "+351 900 000 002")]

type Rows = Iterable[tuple[object, ...]]


def guests(dice: random.Random) -> Rows:
    """Ana and João are here, and so is the hotel at the harbour."""
    known = {1: ("ana-17", 2_000), 2: ("joao-04", 500), HOTEL: ("hotel-harbour", 3_000)}
    for guest in range(1, GUESTS + 1):
        yield (
            guest,
            *known.get(guest, (f"guest-{guest:05}", dice.randrange(200, 15_000))),
        )


def rides(dice: random.Random) -> Iterator[tuple[int, int, date, str]]:
    """Some guests ride every day, and most of them begin near their own door."""
    everybody = range(1, GUESTS + 1)
    home = {guest: dice.choice(DISTRICTS) for guest in everybody} | {HOTEL: "Harbour"}
    often = {guest: dice.lognormvariate(0, 1) for guest in everybody}
    often |= {1: 1.65, HOTEL: 60, NEW: 0}
    who = dice.choices(everybody, list(often.values()), k=RIDES)
    for ride, somebody in enumerate(who, 1):
        day = FIRST + timedelta(days=ride * 365 // (RIDES + 1))
        guest = NEW if day.month == 12 and dice.random() < 0.0015 else somebody
        at_home = dice.random() < (0.97 if guest == HOTEL else 0.6)
        yield ride, guest, day, home[guest] if at_home else dice.choice(DISTRICTS)


def fill(line: Line, seed: int = 65) -> None:
    """Makes the five tables, and carries the whole year into them."""
    dice = random.Random(seed)
    booked = list(rides(dice))
    things: list[tuple[object, ...]] = []
    deliveries: list[tuple[object, ...]] = []
    for ride, _, day, _ in booked:
        if dice.random() >= 0.04:
            continue
        thing = len(things) + 1
        things.append(
            (thing, ride, day, f"{dice.choice(COLOURS)} {dice.choice(NOUNS)}")
        )
        if dice.random() < 0.45:
            asked = min(day + timedelta(days=dice.randrange(10)), LAST)
            floor = dice.choice([None, 0, 1, 2, 3, 4])
            cents = 500 + 110 * dice.randrange(200, 15_000) // 1_000
            courier = dice.choice(COURIERS)[0]
            deliveries.append((thing, asked, "Reception", floor, cents, courier))
    tables: list[tuple[str, Rows]] = [
        ("guests", guests(dice)),
        ("rides", booked),
        ("things", things),
        ("couriers", COURIERS),
        ("deliveries", deliveries),
    ]
    with line.transaction():
        line.execute((HERE / "shelf.sql").read_bytes())
        for name, rows in tables:
            with line.cursor().copy(f"COPY {name} FROM STDIN".encode()) as copy:
                for row in rows:
                    copy.write_row(row)
    line.execute("VACUUM ANALYZE")


if __name__ == "__main__":
    with psycopg.Connection.connect(sys.argv[1], autocommit=True) as mine:
        fill(mine)
