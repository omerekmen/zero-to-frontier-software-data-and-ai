"""Decorator. Free to change: what is wrapped around a thing."""

from collections.abc import Callable

type Cake = Callable[[], str]


def nata() -> str:
    return "a pastel de nata"


def in_box(cake: Cake) -> Cake:
    return lambda: f"a box with {cake()}"


def in_bag(cake: Cake) -> Cake:
    return lambda: f"a bag with {cake()}"


def show() -> list[str]:
    return [nata(), in_bag(in_box(nata))()]
