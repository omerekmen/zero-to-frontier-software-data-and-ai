"""Factory method. Free to change: which thing is made in the middle of the work."""

from collections.abc import Callable


def croissant() -> str:
    return "a croissant"


def toast() -> str:
    return "a toast"


def serve(make: Callable[[], str]) -> str:
    return f"here you are: {make()}"


def show() -> list[str]:
    return [serve(croissant), serve(toast)]
