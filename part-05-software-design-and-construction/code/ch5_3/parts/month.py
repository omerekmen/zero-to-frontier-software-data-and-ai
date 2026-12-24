"""On the last day of the month: one statement for all rides of a customer."""

from parts.needs import Post, Shelf
from parts.tax import tax_in


def statement(customer: str, shelf: Shelf, post: Post) -> None:
    rides = [ride for ride in shelf.rides() if ride.guest == customer]
    lines = [f"ride {ride.number}: {ride.price / 100:.2f}" for ride in rides]
    total = sum(ride.price for ride in rides)
    tax = tax_in(total)
    lines.append(f"Together: {total / 100:.2f} euros, {tax / 100:.2f} of it tax.")
    post.send(customer, "\n".join(lines))
