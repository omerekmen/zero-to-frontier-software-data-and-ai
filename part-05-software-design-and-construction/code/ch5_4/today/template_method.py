"""Template method. Free to change: one step in the middle of a fixed plan."""

from collections.abc import Callable


def monday() -> str:
    return "water the flowers"


def friday() -> str:
    return "count the money"


def close(extra: Callable[[], str]) -> str:
    return f"lock the door, {extra()}, lights off"


def show() -> list[str]:
    return [f"Monday: {close(monday)}", f"Friday: {close(friday)}"]
