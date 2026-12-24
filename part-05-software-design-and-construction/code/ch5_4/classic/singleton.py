"""Singleton. There is only one, and everybody can reach it."""

from __future__ import annotations

from typing import ClassVar


class Till:
    _only: ClassVar[Till | None] = None

    def __init__(self) -> None:
        self.cents = 0

    @classmethod
    def instance(cls) -> Till:
        if cls._only is None:
            cls._only = cls()
        return cls._only

    def take(self, cents: int) -> None:
        self.cents += cents


def show() -> list[str]:
    before = Till.instance().cents
    Till.instance().take(300)
    Till.instance().take(250)
    return [f"in the till: {(Till.instance().cents - before) / 100:.2f} euros"]
