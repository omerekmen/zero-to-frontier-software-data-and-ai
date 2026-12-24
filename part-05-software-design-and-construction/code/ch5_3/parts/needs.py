"""What the four programs need from the world."""

from typing import Protocol

from parts.ride import Ride


class Shelf(Protocol):
    """A place that keeps rides."""

    def add(self, ride: Ride) -> None: ...

    def rides(self) -> list[Ride]: ...


class Post(Protocol):
    """A way to tell somebody something."""

    def send(self, to: str, text: str) -> None: ...
