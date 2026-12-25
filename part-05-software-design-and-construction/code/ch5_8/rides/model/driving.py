"""Driving: what happens in the car. Its words: trip, driver, seat, take, get in, get out."""

from dataclasses import dataclass


class NotPossible(Exception):
    """A rule of driving says no."""


@dataclass(frozen=True)
class GuestGotOut:
    request: int
    driver: int


class Trip:
    """One way of a car through the city. Whoever wants to change it has to ask it."""

    def __init__(self, driver: int, *, shared: bool = False, seats: int = 4):
        self.driver, self.shared, self.seats = driver, shared, seats
        self.expected: set[int] = set()  # their requests: these guests will get in
        self.on_board: set[int] = set()
        self.arrived: list[int] = []

    def take(self, request: int, *, shared: bool = False) -> None:
        """Keeps a seat for a guest."""
        guests = self.expected | self.on_board
        if request in guests:
            return  # the same news has come twice
        if guests and not (self.shared and shared):
            raise NotPossible("somebody does not want to share the car")
        if len(guests) == self.seats:
            raise NotPossible("the car is full")
        self.expected.add(request)

    def get_in(self, request: int) -> None:
        if request not in self.expected:
            raise NotPossible("nobody expects this guest")
        self.expected.remove(request)
        self.on_board.add(request)

    def get_out(self, request: int) -> GuestGotOut:
        if request not in self.on_board:
            raise NotPossible("this guest is not in the car")
        self.on_board.remove(request)
        self.arrived.append(request)
        return GuestGotOut(request, self.driver)

    def does_not_come(self, request: int) -> bool:
        """Is the seat free again? Not if the guest already sits on it."""
        if request not in self.expected:
            return False
        self.expected.remove(request)
        return True

    @property
    def is_over(self) -> bool:
        return not self.expected and not self.on_board
