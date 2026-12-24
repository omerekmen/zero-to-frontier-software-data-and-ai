"""Prototype. Free to change: the example that is copied."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Drink(ABC):
    @abstractmethod
    def clone(self) -> Drink: ...

    @abstractmethod
    def set_milk(self, milk: str) -> None: ...

    @abstractmethod
    def text(self) -> str: ...


class Coffee(Drink):
    def __init__(self, size: str, milk: str) -> None:
        self.size = size
        self.milk = milk

    def clone(self) -> Drink:
        return Coffee(self.size, self.milk)

    def set_milk(self, milk: str) -> None:
        self.milk = milk

    def text(self) -> str:
        return f"a {self.size} coffee with {self.milk} milk"


def show() -> list[str]:
    first: Drink = Coffee("large", "cow")
    second = first.clone()
    second.set_milk("oat")
    return [f"first: {first.text()}", f"the same again, but: {second.text()}"]
