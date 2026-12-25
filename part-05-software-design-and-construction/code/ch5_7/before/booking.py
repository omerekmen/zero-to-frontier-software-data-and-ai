"""Booking: somebody wants to go somewhere. Its words: request, guest, offer, accept, cancel."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from three.money import Money

FREE = timedelta(minutes=5)
PATIENCE = timedelta(minutes=10)


class NotPossible(Exception):
    """A rule of booking says no."""


@dataclass(frozen=True)
class RequestAccepted:
    request: int
    driver: int


@dataclass(frozen=True)
class RequestCancelled:
    request: int
    driver: int | None
    late: bool


def offer(km: float) -> Money:
    return Money(325 + round(95 * km))


class Request:
    """What a guest wishes, from the tap on the button until a driver takes it."""

    def __init__(self, number: int, asked: datetime, price: Money):
        self.number, self.asked, self.price = number, asked, price
        self.driver: int | None = None
        self.promised: datetime | None = None  # when will the driver be there?
        self.cancelled = False

    def accept(self, driver: int, promised: datetime) -> RequestAccepted:
        if self.driver or self.cancelled:
            raise NotPossible("somebody was faster, or the guest has gone")
        self.driver, self.promised = driver, promised
        return RequestAccepted(self.number, driver)

    def reopen(self) -> None:
        """The driver cannot come after all. Who else can?"""
        self.driver = self.promised = None

    def cancel(self, now: datetime) -> RequestCancelled:
        if self.cancelled:
            raise NotPossible("this request has already been cancelled")
        self.cancelled = True
        return RequestCancelled(self.number, self.driver, self.costs_something(now))

    def costs_something(self, now: datetime) -> bool:
        """Not in the first five minutes, and not if the driver is very late."""
        if self.promised is None:
            return False
        return now > self.asked + FREE and now <= self.promised + PATIENCE
