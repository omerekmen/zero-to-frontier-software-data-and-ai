"""Two kinds of rides and three questions, in the way of Fatma: each function knows one
answer for every kind."""

from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    km: int


@dataclass(frozen=True)
class Airport:
    km: int


type Ride = City | Airport


def price(ride: Ride) -> int:
    """In cents."""
    match ride:
        case City(km):
            return 325 + 95 * km
        case Airport():
            return 2000


def minutes(ride: Ride) -> int:
    """So long is the car busy."""
    match ride:
        case City(km):
            return 3 * km
        case Airport(km):
            return 2 * km


def line(ride: Ride) -> str:
    """For the receipt."""
    match ride:
        case City(km):
            return f"in the city, {km} km"
        case Airport(km):
            return f"to the airport, {km} km"


def co2(ride: Ride) -> int:
    """In grams."""
    match ride:
        case City(km):
            return 160 * km
        case Airport(km):
            return 120 * km
