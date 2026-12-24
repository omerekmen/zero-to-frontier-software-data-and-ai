"""Factory method. Free to change: which thing is made in the middle of the work."""

from abc import ABC, abstractmethod


class Snack(ABC):
    @abstractmethod
    def text(self) -> str: ...


class Croissant(Snack):
    def text(self) -> str:
        return "a croissant"


class Toast(Snack):
    def text(self) -> str:
        return "a toast"


class Counter(ABC):
    @abstractmethod
    def make(self) -> Snack: ...

    def serve(self) -> str:
        return f"here you are: {self.make().text()}"


class CroissantCounter(Counter):
    def make(self) -> Snack:
        return Croissant()


class ToastCounter(Counter):
    def make(self) -> Snack:
        return Toast()


def show() -> list[str]:
    return [CroissantCounter().serve(), ToastCounter().serve()]
