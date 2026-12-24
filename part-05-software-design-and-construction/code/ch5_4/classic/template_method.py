"""Template method. Free to change: one step in the middle of a fixed plan."""

from abc import ABC, abstractmethod


class Evening(ABC):
    def close(self) -> str:
        return f"lock the door, {self.extra()}, lights off"

    @abstractmethod
    def extra(self) -> str: ...


class Monday(Evening):
    def extra(self) -> str:
        return "water the flowers"


class Friday(Evening):
    def extra(self) -> str:
        return "count the money"


def show() -> list[str]:
    return [f"Monday: {Monday().close()}", f"Friday: {Friday().close()}"]
