"""One class for everybody. Every team has added what it needs, and nobody dares to remove a line."""

from dataclasses import dataclass


@dataclass
class Ride:
    number: int
    guest: str
    phone: str
    pickup: str
    goal: str
    asked: int
    driver: int | None = None
    plate: str | None = None
    accepted: int | None = None
    got_in: int | None = None
    got_out: int | None = None
    km: float | None = None
    cancelled: int | None = None
    late: bool | None = None
    cents: int | None = None
    payers: int | None = None
    invoice: int | None = None
    paid: int | None = None
    rating: int | None = None


def accept(ride: Ride) -> None:
    if ride.accepted or ride.cancelled:
        raise ValueError
    ride.driver, ride.plate, ride.accepted = 17, "00-XY-17", ride.asked + 2


def cancel(ride: Ride, minutes: int) -> None:
    if ride.cancelled or ride.got_in:
        raise ValueError
    ride.cancelled = (ride.accepted or ride.asked) + minutes
    ride.late = bool(ride.accepted and minutes >= 5)
    if ride.late:
        ride.cents, ride.payers = 400, 1


def get_in(ride: Ride) -> None:
    if not ride.accepted or ride.cancelled or ride.got_in:
        raise ValueError
    ride.got_in = ride.accepted + 7


def get_out(ride: Ride) -> None:
    if not ride.got_in or ride.got_out:
        raise ValueError
    ride.got_out, ride.km = ride.got_in + 12, 4.2
    ride.cents, ride.payers = 724, 1


def write_invoice(ride: Ride) -> None:
    if not ride.cents or ride.invoice:
        raise ValueError
    ride.invoice = 1


def pay(ride: Ride) -> None:
    if not ride.invoice or ride.paid:
        raise ValueError
    ride.paid = ride.asked + 600


def rate(ride: Ride) -> None:
    if not ride.got_out or ride.rating:
        raise ValueError
    ride.rating = 5
