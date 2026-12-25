"""Driving: what happens in the car. Its words: trip, driver, get in, get out."""

from dataclasses import dataclass


class NotPossible(Exception):
    """A rule of driving says no."""


@dataclass(frozen=True)
class GuestGotOut:
    request: int
    driver: int


class Trip:
    """One way of a car through the city. Whoever wants to change it has to ask it."""

    def __init__(self, driver: int, request: int):
        self.driver, self.request = driver, request
        self.on_board = self.is_over = False

    def get_in(self) -> None:
        if self.on_board or self.is_over:
            raise NotPossible("nobody expects this guest")
        self.on_board = True

    def get_out(self) -> GuestGotOut:
        if not self.on_board:
            raise NotPossible("this guest is not in the car")
        self.on_board, self.is_over = False, True
        return GuestGotOut(self.request, self.driver)

    def does_not_come(self) -> bool:
        """Is the seat free again? Not if the guest already sits on it."""
        if self.on_board or self.is_over:
            return False
        self.is_over = True
        return True
