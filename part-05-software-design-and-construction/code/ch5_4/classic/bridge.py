"""Bridge. Free to change: two things that have nothing to do with each other."""

from abc import ABC, abstractmethod


class Medium(ABC):
    @abstractmethod
    def say(self, text: str) -> str: ...


class Board(Medium):
    def say(self, text: str) -> str:
        return f"on the board: {text.upper()}"


class Voice(Medium):
    def say(self, text: str) -> str:
        return f"out loud: {text}!"


class News(ABC):
    def __init__(self, medium: Medium) -> None:
        self.medium = medium

    @abstractmethod
    def tell(self) -> str: ...


class Offer(News):
    def tell(self) -> str:
        return self.medium.say("today fish")


class Closing(News):
    def tell(self) -> str:
        return self.medium.say("closed at 8")


def show() -> list[str]:
    board, voice = Board(), Voice()
    all_news = [Offer(board), Closing(board), Offer(voice), Closing(voice)]
    return [news.tell() for news in all_news]
