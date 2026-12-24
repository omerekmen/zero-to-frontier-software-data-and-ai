"""In the evening: what has a driver earned?"""

from parts.needs import Post, Shelf
from parts.tax import tax_in

DRIVERS_SHARE = 0.8


def earnings(name: str, shelf: Shelf, post: Post) -> None:
    total = sum(ride.price for ride in shelf.rides() if ride.driver == name)
    share = round((total - tax_in(total)) * DRIVERS_SHARE)
    post.send(name, f"Your share: {share / 100:.2f} euros.")
