"""Mediator. Free to change: the rules between people who do not talk to each other."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Mediator(ABC):
    @abstractmethod
    def comes(self, guest: Guest) -> None: ...

    @abstractmethod
    def leaves(self, guest: Guest) -> None: ...


class Guest:
    def __init__(self, name: str, mediator: Mediator) -> None:
        self.name = name
        self.mediator = mediator

    def come(self) -> None:
        self.mediator.comes(self)

    def leave(self) -> None:
        self.mediator.leaves(self)


class HeadWaiter(Mediator):
    """There is one table at the window, and everybody wants it."""

    def __init__(self) -> None:
        self.at_window: Guest | None = None
        self.waiting: list[Guest] = []
        self.news: list[str] = []

    def comes(self, guest: Guest) -> None:
        if self.at_window is None:
            self.at_window = guest
            self.news.append(f"{guest.name} sits at the window")
        else:
            self.waiting.append(guest)
            self.news.append(f"{guest.name} has to wait")

    def leaves(self, guest: Guest) -> None:
        if self.at_window is guest:
            self.at_window = None
            if self.waiting:
                self.comes(self.waiting.pop(0))


def show() -> list[str]:
    waiter = HeadWaiter()
    ana, ben = Guest("ana", waiter), Guest("ben", waiter)
    ana.come()
    ben.come()
    ana.leave()
    return waiter.news
