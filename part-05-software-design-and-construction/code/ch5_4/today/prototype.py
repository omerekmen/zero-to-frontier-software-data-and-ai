"""Prototype. Free to change: the example that is copied."""

from copy import replace
from dataclasses import dataclass


@dataclass(frozen=True)
class Coffee:
    size: str
    milk: str

    def text(self) -> str:
        return f"a {self.size} coffee with {self.milk} milk"


def show() -> list[str]:
    first = Coffee("large", "cow")
    second = replace(first, milk="oat")
    return [f"first: {first.text()}", f"the same again, but: {second.text()}"]
