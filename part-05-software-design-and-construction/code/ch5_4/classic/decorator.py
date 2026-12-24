"""Decorator. Free to change: what is wrapped around a thing."""

from abc import ABC, abstractmethod


class Cake(ABC):
    @abstractmethod
    def text(self) -> str: ...


class Nata(Cake):
    def text(self) -> str:
        return "a pastel de nata"


class Wrapped(Cake):
    def __init__(self, inner: Cake) -> None:
        self.inner = inner

    def text(self) -> str:
        return self.inner.text()


class InBox(Wrapped):
    def text(self) -> str:
        return f"a box with {super().text()}"


class InBag(Wrapped):
    def text(self) -> str:
        return f"a bag with {super().text()}"


def show() -> list[str]:
    cake: Cake = Nata()
    return [cake.text(), InBag(InBox(cake)).text()]
