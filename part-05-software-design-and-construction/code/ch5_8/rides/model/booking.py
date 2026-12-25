"""Booking: somebody wants to go somewhere. Its words: request, guest, offer, accept, cancel."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from .money import Money

FREE = timedelta(minutes=5)
PATIENCE = timedelta(minutes=10)
SHARED = 30  # percent less for whoever shares the car with a stranger


class NotPossible(Exception):
    """A rule of booking says no."""


@dataclass(frozen=True)
class RequestAccepted:
    request: int
    driver: int
    shared: bool


@dataclass(frozen=True)
class RequestCancelled:
    request: int
    driver: int | None
    late: bool


def offer(km: float, *, shared: bool = False) -> Money:
    price = Money(325 + round(95 * km))
    return price.less(SHARED) if shared else price


class Request:
    """What a guest wishes, from the tap on the button until a driver takes it."""

    def __init__(
        self, number: int, asked: datetime, price: Money, *, shared: bool = False
    ):
        self.number, self.asked, self.price, self.shared = number, asked, price, shared
        self.driver: int | None = None
        self.promised: datetime | None = None  # when will the driver be there?
        self.cancelled = False

    def accept(self, driver: int, promised: datetime) -> RequestAccepted:
        if self.driver or self.cancelled:
            raise NotPossible("somebody was faster, or the guest has gone")
        self.driver, self.promised = driver, promised
        return RequestAccepted(self.number, driver, self.shared)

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
