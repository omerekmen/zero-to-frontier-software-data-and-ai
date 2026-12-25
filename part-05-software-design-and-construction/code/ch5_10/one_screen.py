"""The same screen, asked for in four ways: my last ten rides, with the names of the drivers."""

import json
from typing import Any

from wire import write

type Json = dict[str, Any]

NAMES = ("Ben", "Eva", "Finn", "Dana")
DRIVERS: list[Json] = [
    {
        "number": str(number),
        "name": name,
        "stars": 4.8,
        "car": {"plate": f"RI-{number}17", "colour": "blue", "seats": 4},
        "photo": f"https://rides.example/photos/{number}.jpg",
    }
    for number, name in enumerate(NAMES)
]
RIDES: list[Json] = [
    {
        "number": str(number),
        "state": "arrived",
        "from": "station",
        "to": ("castle", "airport")[number % 2],
        "price": {"amount": (525, 1095)[number % 2], "currency": "EUR"},
        "asked_at": f"2026-12-{number:02}T22:52:00Z",
        "driver": f"/drivers/{number % 4}",
    }
    for number in range(10, 0, -1)
]


def size(*answers: object) -> int:
    return sum(len(json.dumps(answer).encode()) for answer in answers)


def driver(ride: Json) -> Json:
    return DRIVERS[int(ride["driver"][-1])]


def main() -> None:
    needed = {ride["driver"]: driver(ride) for ride in RIDES}
    with_driver = [{**ride, "driver": driver(ride)} for ride in RIDES]
    only = [
        {
            "to": ride["to"],
            "price": {"amount": ride["price"]["amount"]},
            "driver": {"name": driver(ride)["name"]},
        }
        for ride in RIDES
    ]
    numbers = b"".join(
        write(
            {
                1: write(
                    {
                        1: ride["to"],
                        2: write({1: ride["price"]["amount"]}),
                        3: write({1: driver(ride)["name"]}),
                    }
                )
            }
        )
        for ride in RIDES
    )
    ways = {
        "the rides, then every driver": (
            2,
            1 + len(needed),
            size(RIDES, *needed.values()),
        ),
        "the rides, with their drivers": (1, 1, size(with_driver)),
        "only what the screen needs": (1, 1, size(only)),
        "the same, with numbers": (1, 1, len(numbers)),
    }
    print(f"{'':32}rounds  questions  bytes")
    for name, (rounds, questions, bytes_) in ways.items():
        print(f"{name:32}{rounds:6}{questions:11}{bytes_:7,}")


if __name__ == "__main__":
    main()
