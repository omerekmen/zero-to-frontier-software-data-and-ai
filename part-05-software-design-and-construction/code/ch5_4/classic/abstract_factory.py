"""Abstract factory. Free to change: a whole set of things that fit together."""

from abc import ABC, abstractmethod


class Vessel(ABC):
    @abstractmethod
    def text(self) -> str: ...


class Cup(Vessel):
    def text(self) -> str:
        return "a cup"


class Glass(Vessel):
    def text(self) -> str:
        return "a glass"


class Light(ABC):
    @abstractmethod
    def text(self) -> str: ...


class Window(Light):
    def text(self) -> str:
        return "an open window"


class Candle(Light):
    def text(self) -> str:
        return "a candle"


class Table(ABC):
    @abstractmethod
    def vessel(self) -> Vessel: ...

    @abstractmethod
    def light(self) -> Light: ...


class MorningTable(Table):
    def vessel(self) -> Vessel:
        return Cup()

    def light(self) -> Light:
        return Window()


class EveningTable(Table):
    def vessel(self) -> Vessel:
        return Glass()

    def light(self) -> Light:
        return Candle()


def lay(table: Table) -> str:
    return f"{table.vessel().text()} and {table.light().text()}"


def show() -> list[str]:
    return [
        f"in the morning: {lay(MorningTable())}",
        f"in the evening: {lay(EveningTable())}",
    ]
