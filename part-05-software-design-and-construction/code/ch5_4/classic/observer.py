"""Observer. Free to change: who wants to know."""

from abc import ABC, abstractmethod


class Observer(ABC):
    @abstractmethod
    def update(self, dish: str) -> None: ...


class Subject:
    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def attach(self, observer: Observer) -> None:
        self._observers.append(observer)

    def notify(self, dish: str) -> None:
        for observer in self._observers:
            observer.update(dish)


class Kitchen(Subject):
    def bake(self, dish: str) -> None:
        self.notify(dish)


class Buzzer(Observer):
    def __init__(self, guest: str, news: list[str]) -> None:
        self.guest = guest
        self.news = news

    def update(self, dish: str) -> None:
        self.news.append(f"{self.guest} hears: the {dish} is ready")


def show() -> list[str]:
    news: list[str] = []
    kitchen = Kitchen()
    kitchen.attach(Buzzer("ana", news))
    kitchen.attach(Buzzer("ben", news))
    kitchen.bake("pizza")
    return news
