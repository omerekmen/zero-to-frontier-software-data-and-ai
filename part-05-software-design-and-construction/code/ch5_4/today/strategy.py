"""Strategy. Free to change: how something is worked out."""

from collections.abc import Callable

type Eaten = dict[str, int]


def equal_parts(eaten: Eaten) -> list[int]:
    return [sum(eaten.values()) // len(eaten)] * len(eaten)


def each_his_own(eaten: Eaten) -> list[int]:
    return list(eaten.values())


def bill(eaten: Eaten, split: Callable[[Eaten], list[int]]) -> str:
    shares = zip(eaten, split(eaten), strict=True)
    return ", ".join(f"{name} {cents / 100:.2f}" for name, cents in shares)


def show() -> list[str]:
    eaten = {"ana": 400, "ben": 1800}
    return [
        f"in equal parts: {bill(eaten, equal_parts)}",
        f"each his own: {bill(eaten, each_his_own)}",
    ]
