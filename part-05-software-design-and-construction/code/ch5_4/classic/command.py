"""Command. Free to change: what is done, and when, and whether it is undone."""

from abc import ABC, abstractmethod


class Kitchen:
    def __init__(self) -> None:
        self.dishes: list[str] = []


class Command(ABC):
    @abstractmethod
    def do(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...


class Cook(Command):
    def __init__(self, kitchen: Kitchen, dish: str) -> None:
        self.kitchen = kitchen
        self.dish = dish

    def do(self) -> None:
        self.kitchen.dishes.append(self.dish)

    def undo(self) -> None:
        self.kitchen.dishes.pop()


class Waiter:
    def __init__(self) -> None:
        self.history: list[Command] = []

    def run(self, command: Command) -> None:
        command.do()
        self.history.append(command)

    def back(self) -> None:
        self.history.pop().undo()


def show() -> list[str]:
    kitchen, waiter = Kitchen(), Waiter()
    waiter.run(Cook(kitchen, "soup"))
    waiter.run(Cook(kitchen, "fish"))
    before = ", ".join(kitchen.dishes)
    waiter.back()
    return [f"ordered: {before}", f"after undo: {', '.join(kitchen.dishes)}"]
