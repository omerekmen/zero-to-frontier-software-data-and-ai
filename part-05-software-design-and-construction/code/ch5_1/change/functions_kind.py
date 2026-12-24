"""Two kinds of rides and three questions, in the way of Fatma: each function knows one
answer for every kind."""

from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    km: int


@dataclass(frozen=True)
class Airport:
    km: int


@dataclass(frozen=True)
class Hourly:
    hours: int


type Ride = City | Airport | Hourly


def price(ride: Ride) -> int:
    """In cents."""
    match ride:
        case City(km):
            return 325 + 95 * km
        case Airport():
            return 2000
        case Hourly(hours):
            return 2800 * hours


def minutes(ride: Ride) -> int:
    """So long is the car busy."""
    match ride:
        case City(km):
            return 3 * km
        case Airport(km):
            return 2 * km
        case Hourly(hours):
            return 60 * hours


def line(ride: Ride) -> str:
    """For the receipt."""
    match ride:
        case City(km):
            return f"in the city, {km} km"
        case Airport(km):
            return f"to the airport, {km} km"
        case Hourly(hours):
            return f"by the hour, {hours} h"
