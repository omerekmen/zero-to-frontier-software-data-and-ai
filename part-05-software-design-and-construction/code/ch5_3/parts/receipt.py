"""A ride is over: write it down, and send the receipt."""

from parts.needs import Post, Shelf
from parts.ride import Ride
from parts.tax import tax_in


def finish(ride: Ride, shelf: Shelf, post: Post) -> None:
    shelf.add(ride)
    tax = tax_in(ride.price)
    text = f"Your ride: {ride.price / 100:.2f} euros, {tax / 100:.2f} of it tax."
    post.send(ride.guest, text)
