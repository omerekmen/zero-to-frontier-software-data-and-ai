"""Builder. Free to change: what comes out of the same steps."""

from abc import ABC, abstractmethod

PRICES = {"rye bread": 150, "cheese": 200, "tomato": 80}


class Builder(ABC):
    @abstractmethod
    def add(self, part: str) -> None: ...

    @abstractmethod
    def result(self) -> str: ...


class PlateBuilder(Builder):
    def __init__(self) -> None:
        self.parts: list[str] = []

    def add(self, part: str) -> None:
        self.parts.append(part)

    def result(self) -> str:
        return ", ".join(self.parts)


class BillBuilder(Builder):
    def __init__(self) -> None:
        self.cents = 0

    def add(self, part: str) -> None:
        self.cents += PRICES[part]

    def result(self) -> str:
        return f"{self.cents / 100:.2f} euros"


class Cook:
    def __init__(self, builder: Builder) -> None:
        self.builder = builder

    def make(self) -> str:
        self.builder.add("rye bread")
        self.builder.add("cheese")
        self.builder.add("tomato")
        return self.builder.result()


def show() -> list[str]:
    return [
        f"on the plate: {Cook(PlateBuilder()).make()}",
        f"on the bill: {Cook(BillBuilder()).make()}",
    ]
