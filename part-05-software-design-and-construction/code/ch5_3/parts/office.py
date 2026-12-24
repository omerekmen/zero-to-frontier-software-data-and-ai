"""Once a month: how much tax do we owe?"""

from parts.needs import Post, Shelf
from parts.tax import tax_in

TAX_OFFICE = "tax@state.test"


def tax_due(shelf: Shelf, post: Post) -> None:
    total = sum(ride.price for ride in shelf.rides())
    post.send(TAX_OFFICE, f"Tax of this month: {tax_in(total) / 100:.2f} euros.")
