"""Whoever wants to know that something has happened, gets a call."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Ride:
    number: int
    guest: str
    driver: str
    cents: int


type Listener = Callable[[Ride], None]


class Bell:
    """Rings when a ride is over. It does not know who is listening."""

    def __init__(self) -> None:
        self.listeners: list[Listener] = []

    def ring(self, ride: Ride) -> None:
        for listener in self.listeners:
            listener(ride)


class SturdyBell(Bell):
    """Everybody hears it, whatever the others do."""

    def ring(self, ride: Ride) -> None:
        problems = []
        for listener in tuple(self.listeners):
            try:
                listener(ride)
            except Exception as problem:  # noqa: BLE001 - it is reported below
                problems.append(problem)
        if problems:
            raise ExceptionGroup("some listeners have failed", problems)
