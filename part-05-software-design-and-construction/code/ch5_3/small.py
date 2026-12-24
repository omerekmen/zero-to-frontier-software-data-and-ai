"""Two small needs instead of a large one. Whoever only reads, asks only for reading."""

from typing import Protocol

from parts.needs import Post
from parts.ride import Ride
from parts.tax import tax_in


class RideList(Protocol):
    def rides(self) -> list[Ride]: ...


def tax_due(shelf: RideList, post: Post) -> None:
    total = sum(ride.price for ride in shelf.rides())
    post.send("tax@state.test", f"Tax of this month: {tax_in(total) / 100:.2f} euros.")


class TwoRides:
    """A stand-in for the test. It has one button, because nobody needs a second one."""

    def rides(self) -> list[Ride]:
        return [Ride(1, "ana", "ben", 1060), Ride(2, "museum", "rosa", 2120)]


class Notebook:
    """A stand-in for the post. It only writes down what it should have sent."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, to: str, text: str) -> None:
        self.sent.append((to, text))


if __name__ == "__main__":
    notebook = Notebook()
    tax_due(TwoRides(), notebook)
    print(notebook.sent)
