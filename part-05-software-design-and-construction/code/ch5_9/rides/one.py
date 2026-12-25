"""One house: all parts live in the same program, and call each other over the shoulder."""

import sys
from pathlib import Path

from .billing import Billing
from .booking import Booking
from .maps import Maps
from .post import Post
from .road import open_house


def main(port: str, folder: str) -> None:
    path = Path(folder) / "rides.db"
    billing, post = Billing(path), Post(path)

    def arrived(ride: int, guest: str, cents: int) -> None:
        billing.write(ride, guest, cents)
        post.thank(ride, guest, cents)

    booking = Booking(path, Maps().way, billing.price, arrived)
    open_house(int(port), ask=booking.ask, arrive=booking.arrive)


if __name__ == "__main__":
    main(*sys.argv[1:])
