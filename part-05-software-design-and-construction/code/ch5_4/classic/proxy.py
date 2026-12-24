"""Proxy. Free to change: when, and for whom, the real thing begins to work."""

from abc import ABC, abstractmethod


class Oven(ABC):
    @abstractmethod
    def bake(self, dish: str) -> list[str]: ...


class RealOven(Oven):
    def __init__(self) -> None:
        self.news = ["the oven is hot"]

    def bake(self, dish: str) -> list[str]:
        news, self.news = self.news, []
        return [*news, f"one {dish}"]


class SleepingOven(Oven):
    def __init__(self) -> None:
        self.real: RealOven | None = None

    def bake(self, dish: str) -> list[str]:
        if self.real is None:
            self.real = RealOven()
        return self.real.bake(dish)


def show() -> list[str]:
    oven: Oven = SleepingOven()
    return ["the oven is cold", *oven.bake("pizza"), *oven.bake("pizza")]
