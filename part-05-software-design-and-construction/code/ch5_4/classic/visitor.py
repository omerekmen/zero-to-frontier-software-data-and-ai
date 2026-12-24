"""Visitor. Free to change: what one wants to know about a fixed set of things."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Room(ABC):
    @abstractmethod
    def accept(self, visitor: Visitor) -> str: ...


class Kitchen(Room):
    def __init__(self, extinguishers: int, fridge: int) -> None:
        self.extinguishers = extinguishers
        self.fridge = fridge

    def accept(self, visitor: Visitor) -> str:
        return visitor.visit_kitchen(self)


class Bar(Room):
    def __init__(self, exits: int, ice: str) -> None:
        self.exits = exits
        self.ice = ice

    def accept(self, visitor: Visitor) -> str:
        return visitor.visit_bar(self)


class Visitor(ABC):
    @abstractmethod
    def visit_kitchen(self, kitchen: Kitchen) -> str: ...

    @abstractmethod
    def visit_bar(self, bar: Bar) -> str: ...


class FireInspector(Visitor):
    def visit_kitchen(self, kitchen: Kitchen) -> str:
        return f"{kitchen.extinguishers} extinguishers"

    def visit_bar(self, bar: Bar) -> str:
        return f"{bar.exits} exits"


class HealthInspector(Visitor):
    def visit_kitchen(self, kitchen: Kitchen) -> str:
        return f"{kitchen.fridge} degrees in the fridge"

    def visit_bar(self, bar: Bar) -> str:
        return f"{bar.ice} ice"


def show() -> list[str]:
    rooms = [Kitchen(extinguishers=2, fridge=4), Bar(exits=3, ice="clean")]
    fire, health = FireInspector(), HealthInspector()
    return [
        f"fire: {', '.join(room.accept(fire) for room in rooms)}",
        f"health: {', '.join(room.accept(health) for room in rooms)}",
    ]
