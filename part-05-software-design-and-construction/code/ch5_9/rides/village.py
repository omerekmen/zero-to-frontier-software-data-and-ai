"""Four houses: every part is a program of its own, with a database of its own."""

import sys
from pathlib import Path

from .billing import Billing
from .booking import Booking
from .maps import Maps
from .post import Post
from .road import Far, open_house


def main(who: str, port: str, folder: str, *others: str) -> None:
    path = Path(folder) / f"{who}.db"
    match who:
        case "maps":
            open_house(int(port), way=Maps().way)
        case "billing":
            billing = Billing(path)
            open_house(int(port), price=billing.price, write=billing.write)
        case "post":
            open_house(int(port), thank=Post(path).thank)
        case "booking":
            maps, far_billing, post = (Far(int(other)) for other in others)

            def arrived(ride: int, guest: str, cents: int) -> None:
                far_billing.write(ride, guest, cents)
                post.thank(ride, guest, cents)

            booking = Booking(path, maps.way, far_billing.price, arrived)
            open_house(int(port), ask=booking.ask, arrive=booking.arrive)


if __name__ == "__main__":
    main(*sys.argv[1:])
