"""One ride, or many: whoever asks for the price does not have to know."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Ride:
    km: int

    def price(self) -> int:
        return 325 + 95 * self.km


@dataclass(frozen=True)
class Trip:
    """Rides that belong together, and trips that belong together."""

    parts: tuple[Ride | Trip, ...]

    def price(self) -> int:
        return sum(part.price() for part in self.parts)
