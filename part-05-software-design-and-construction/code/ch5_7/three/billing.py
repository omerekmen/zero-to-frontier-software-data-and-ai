"""Billing: who has to pay what. Its words: bill, reason, amount, part, pay."""

from .money import Money

LATE_NO = Money(400)


class NotPossible(Exception):
    """A rule of billing says no."""


class Bill:
    """The parts always add up to the amount, and nobody pays the same part twice."""

    def __init__(self, reason: str, amount: Money):
        self.reason, self.amount = reason, amount
        self.parts = [amount]
        self.paid: set[int] = set()

    def split(self, people: int) -> None:
        if self.paid:
            raise NotPossible("somebody has already paid")
        self.parts = self.amount.split(people)

    def pay(self, part: int) -> Money:
        if part in self.paid:
            raise NotPossible("this part has already been paid")
        self.paid.add(part)
        return self.parts[part]

    @property
    def is_paid(self) -> bool:
        return len(self.paid) == len(self.parts)
