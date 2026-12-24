"""A core that decides, and a thin shell that talks to the world."""

import csv
from collections.abc import Iterable
from pathlib import Path

from fatma import Airport, City, Ride, payout


def to_ride(kind: str, km: str, end: str) -> Ride:
    """From three words to a ride. Whatever we do not know is refused here."""
    match kind:
        case "city":
            return City(int(km), end)
        case "airport":
            return Airport(int(km), end)
        case _:
            raise ValueError(f"no such kind of ride: {kind}")


def letter(name: str, rides: Iterable[Ride]) -> str:
    """From rides to the text of a letter."""
    done = [ride for ride in rides if ride.end == "done"]
    euros = payout(done) / 100
    return f"Dear {name},\nyou have driven {len(done)} rides, and you get {euros:.2f} euros."


def main() -> None:
    """The shell: only here do we touch the disk and the screen."""
    with Path(__file__).with_name("evening.csv").open(newline="") as file:
        rides = [to_ride(*row) for row in csv.reader(file)]
    print(letter("Ben", rides))


if __name__ == "__main__":
    main()
