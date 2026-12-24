"""The invoice of a company for the rides of one month: python3.15 invoice.py november.csv"""

import csv
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

BASE_PRICE = 325  # all amounts are in cents
PRICE_PER_KM = 95
AIRPORT_PRICE = 2000
CANCELLATION_FEE = 300

FREE_SECONDS = 5 * 60  # so long, cancelling costs nothing
NIGHT_BEGINS = 22
NIGHT_ENDS = 6
NIGHT_EXTRA_PERCENT = 25
RIDES_FOR_DISCOUNT = 20
DISCOUNT_PERCENT = 10


class BrokenFileError(Exception):
    """Some lines of a file cannot be read."""


@dataclass(frozen=True)
class Ride:
    ordered_at: datetime
    to_airport: bool
    km: int
    cancelled: bool
    seconds: int  # from the order until somebody has cancelled it


def is_night(moment: datetime) -> bool:
    return moment.hour >= NIGHT_BEGINS or moment.hour < NIGHT_ENDS


def price(ride: Ride) -> int:
    if ride.cancelled:
        return CANCELLATION_FEE if ride.seconds > FREE_SECONDS else 0
    cents = AIRPORT_PRICE if ride.to_airport else BASE_PRICE + PRICE_PER_KM * ride.km
    if is_night(ride.ordered_at):
        cents = cents * (100 + NIGHT_EXTRA_PERCENT) // 100
    return cents


def total(rides: list[Ride]) -> int:
    cents = sum(price(ride) for ride in rides)
    driven = sum(not ride.cancelled for ride in rides)
    if driven >= RIDES_FOR_DISCOUNT:
        cents = cents * (100 - DISCOUNT_PERCENT) // 100
    return cents


def invoice(rides: list[Ride]) -> str:
    lines = [
        f"{ride.ordered_at:%Y-%m-%d %H:%M} {price(ride) / 100:8.2f}\n"
        for ride in rides
        if price(ride) > 0
    ]
    return "".join(lines) + f"to pay {total(rides) / 100:18.2f}\n"


def one_of(words: tuple[str, str], text: str) -> str:
    if text not in words:
        raise ValueError(f"{text!r} is neither {words[0]} nor {words[1]}")
    return text


def read_number(what: str, text: str) -> int:
    if not text.isdecimal():
        raise ValueError(f"the {what} must be a whole number, and not {text!r}")
    return int(text)


def read_ride(row: dict[str, str]) -> Ride:
    kind = one_of(("city", "airport"), row["kind"])
    cancelled = one_of(("done", "cancelled"), row["end"]) == "cancelled"
    # Since November, the new app of the drivers has been writing 7 kilometres as 7.0.
    km = row["km"].removesuffix(".0")
    return Ride(
        ordered_at=datetime.fromisoformat(row["ordered_at"]),
        to_airport=kind == "airport",
        km=read_number("kilometres", km),
        cancelled=cancelled,
        seconds=read_number("seconds", row["seconds"]) if cancelled else 0,
    )


def read_rides(path: Path) -> list[Ride]:
    rides = []
    problems = []
    with path.open(newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            try:
                rides.append(read_ride(row))
            except ValueError as error:
                problems.append(f"line {reader.line_num}: {error}")
    if problems:
        raise BrokenFileError("\n".join(problems))
    return rides


def main() -> int:
    path = Path(sys.argv[1])
    try:
        rides = read_rides(path)
    except BrokenFileError as error:
        print(
            f"No invoice, because {path.name} has lines that cannot be read:",
            file=sys.stderr,
        )
        print(error, file=sys.stderr)
        return 1
    print(invoice(rides), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
