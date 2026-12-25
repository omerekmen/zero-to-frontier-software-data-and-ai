"""Ten small changes, and four programs that nobody has touched for two years. Who notices?"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

type Json = dict[str, Any]

RIDE: Json = {
    "number": 17,
    "state": "on_the_way",
    "cents": 525,
    "driver": "Ben",
    "arrives": "2026-12-18T23:52:00+01:00",
}


def app(text: str) -> str:
    """The telephone of Ana."""
    ride = json.loads(text)
    lines = {"waiting": "We are looking", "on_the_way": f"{ride['driver']} is coming"}
    clock, euros = ride["arrives"][11:16], ride["cents"] / 100
    return f"{lines[ride['state']]} at {clock}, {euros:.2f} EUR"


@dataclass
class Ride:
    number: int
    state: str
    cents: int
    driver: str
    arrives: str


def hotel(text: str) -> str:
    """The screen on Nuno's desk. He likes exact types."""
    ride = Ride(**json.loads(text))
    clock = datetime.strptime(ride.arrives, "%Y-%m-%dT%H:%M:%S%z")
    euros = f"{ride.cents // 100}.{ride.cents % 100:02}"
    return f"{ride.number:04d} {ride.driver} at {clock:%H:%M}, {euros} EUR"


def table(text: str) -> str:
    """Marta fills a table. For this, she has never needed a library."""
    [cents] = re.findall(r'"cents": (\d+), "driver"', text)
    [clock] = re.findall(r"T(\d\d:\d\d)", text)
    return f"{clock}, {int(cents) / 100:.2f}"


def careful(text: str) -> str:
    """It takes only what it needs, and has a plan for everything that it does not know."""
    ride = json.loads(text)
    lines = {"waiting": "We are looking", "on_the_way": "Your car is coming"}
    line = lines.get(ride.get("state"), "Your ride goes on")
    city = timezone(timedelta(hours=1))
    clock = datetime.fromisoformat(ride["arrives"]).astimezone(city)
    price = f"{ride['cents'] / 100:.2f} EUR" if "cents" in ride else "price unknown"
    return f"{line} at {clock:%H:%M}, {price}"


CLIENTS = {"app": app, "hotel": hotel, "table": table, "careful": careful}

CHANGES: dict[str, Callable[[Json], Json]] = {
    "a new field": lambda ride: {**ride, "seats": 2},
    "another order": lambda ride: dict(reversed(ride.items())),
    "no spaces": lambda ride: ride,  # this one happens in `write`
    "a new state": lambda ride: {**ride, "state": "in_traffic"},
    "no driver yet": lambda ride: {**ride, "driver": None},
    "the number is a text": lambda ride: {**ride, "number": "17"},
    "525.0 instead of 525": lambda ride: {**ride, "cents": 525.0},
    "cents are now called price": lambda ride: {
        "price" if name == "cents" else name: value for name, value in ride.items()
    },
    "the time in UTC": lambda ride: {**ride, "arrives": "2026-12-18T22:52:00Z"},
    "the time with milliseconds": lambda ride: {
        **ride,
        "arrives": "2026-12-18T23:52:00.000+01:00",
    },
}


def write(ride: Json, change: str) -> str:
    return json.dumps(ride, separators=(",", ":") if change == "no spaces" else None)


def look(client: Callable[[str], str], text: str) -> tuple[str, str]:
    """What does the screen say, and is it true?"""
    try:
        line = client(text)
    except (LookupError, TypeError, ValueError) as error:
        return "breaks", f"{type(error).__name__}: {error}"
    if "unknown" in line:
        return "gap", line
    true = "23:52" in line and line.removesuffix(" EUR").endswith(" 5.25")
    return "fine" if true and "None" not in line else "wrong", line


def matrix() -> dict[str, dict[str, tuple[str, str]]]:
    return {
        name: {
            who: look(client, write(change(RIDE), name))
            for who, client in CLIENTS.items()
        }
        for name, change in CHANGES.items()
    }


def main() -> None:
    print(" " * 28 + "".join(f"{who:9}" for who in CLIENTS))
    results = matrix()
    for name, row in results.items():
        print(f"{name:28}" + "".join(f"{word:9}" for word, _ in row.values()).rstrip())
    print("\nwrong, and nobody gets an error:")
    for name, row in results.items():
        for who, (word, line) in row.items():
            if word == "wrong":
                print(f"  {name:22}{who:7}{line}")


if __name__ == "__main__":
    main()
