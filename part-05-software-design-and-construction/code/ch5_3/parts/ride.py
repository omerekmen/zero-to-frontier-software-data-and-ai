"""What a ride is."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ride:
    number: int
    guest: str
    driver: str
    price: int  # in cents
