"""Interpreter. Free to change: the sentences of a small language."""

from abc import ABC, abstractmethod

MENU = {14: 750, 7: 850}


class Sentence(ABC):
    @abstractmethod
    def cents(self) -> int: ...


class Dish(Sentence):
    def __init__(self, number: int) -> None:
        self.number = number

    def cents(self) -> int:
        return MENU[self.number]


class Times(Sentence):
    def __init__(self, times: int, sentence: Sentence) -> None:
        self.times = times
        self.sentence = sentence

    def cents(self) -> int:
        return self.times * self.sentence.cents()


class Plus(Sentence):
    def __init__(self, left: Sentence, right: Sentence) -> None:
        self.left = left
        self.right = right

    def cents(self) -> int:
        return self.left.cents() + self.right.cents()


def show() -> list[str]:
    slip = Plus(Times(2, Dish(14)), Dish(7))
    return [f"2 x 14 + 7 costs {slip.cents() / 100:.2f} euros"]
