"""Four houses and a rail: whoever has news hangs up a slip, and does not wait for anybody."""

import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path
from time import sleep

from .billing import BASE, PER_KM, Billing
from .booking import Booking
from .maps import Maps
from .post import Post
from .rail import Rail
from .road import Far, open_house


def main(who: str, port: str, folder: str, *others: str) -> None:
    path, rail = Path(folder) / f"{who}.db", Rail(Path(folder) / "rail.db")
    match who:
        case "maps":
            open_house(int(port), way=Maps().way)
        case "billing":
            rail.hang("prices", BASE, PER_KM)
            listen(rail, who, arrived=Billing(path).write)
        case "post":
            listen(rail, who, arrived=Post(path).thank)
        case "booking":
            [maps] = (Far(int(other)) for other in others)

            def price(km: float) -> int:
                """We have our own copy of the prices, so we do not have to ask."""
                base, per_km = rail.last("prices")
                return int(base + round(per_km * km))

            booking = Booking(path, maps.way, price, partial(rail.hang, "arrived"))
            open_house(int(port), ask=booking.ask, arrive=booking.arrive)


def listen(rail: Rail, name: str, **listeners: Callable[..., None]) -> None:
    print("listening", flush=True)
    while True:
        rail.read(name, listeners)
        sleep(0.02)


if __name__ == "__main__":
    main(*sys.argv[1:])
