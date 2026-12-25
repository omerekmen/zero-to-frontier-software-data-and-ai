"""Money is a value: one coin of 2 euros is as good as another. Every context may use it."""

from dataclasses import dataclass
from typing import Self


class OtherCurrency(Exception):
    """Nobody can add euros and francs without a rate."""


@dataclass(frozen=True)
class Money:
    cents: int
    currency: str = "EUR"

    def __add__(self, other: Self) -> Self:
        if other.currency != self.currency:
            raise OtherCurrency(f"{self} and {other}")
        return type(self)(self.cents + other.cents, self.currency)

    def less(self, percent: int) -> Self:
        """The guest pays less, and the cent that cannot be cut stays with us."""
        return type(self)(self.cents - self.cents * percent // 100, self.currency)

    def split(self, people: int) -> list[Self]:
        """The parts always add up to the whole."""
        part, rest = divmod(self.cents, people)
        return [
            type(self)(part + (place < rest), self.currency) for place in range(people)
        ]

    def __str__(self) -> str:
        return f"{self.cents // 100}.{self.cents % 100:02} {self.currency}"
