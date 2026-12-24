"""Chain of responsibility. Free to change: who takes care of something."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Colleague(ABC):
    def __init__(self, boss: Colleague | None = None) -> None:
        self.boss = boss

    @abstractmethod
    def may(self, cents: int) -> bool: ...

    @abstractmethod
    def name(self) -> str: ...

    def refund(self, cents: int) -> str:
        if self.may(cents):
            return f"{cents / 100:.2f} euros: the {self.name()} gives them back"
        if self.boss is None:
            raise LookupError("nobody may do this")
        return self.boss.refund(cents)


class Waiter(Colleague):
    def may(self, cents: int) -> bool:
        return cents <= 500

    def name(self) -> str:
        return "waiter"


class Chef(Colleague):
    def may(self, cents: int) -> bool:
        return cents <= 2000

    def name(self) -> str:
        return "chef"


class Owner(Colleague):
    def may(self, cents: int) -> bool:
        return True

    def name(self) -> str:
        return "owner"


def show() -> list[str]:
    first = Waiter(Chef(Owner()))
    return [first.refund(cents) for cents in [300, 1500, 9000]]
