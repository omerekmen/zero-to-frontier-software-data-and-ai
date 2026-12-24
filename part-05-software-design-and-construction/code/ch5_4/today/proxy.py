"""Proxy. Free to change: when, and for whom, the real thing begins to work."""

from collections.abc import Callable
from functools import cache


def sleeping_oven(news: list[str]) -> Callable[[str], None]:
    @cache
    def heat() -> None:
        news.append("the oven is hot")

    def bake(dish: str) -> None:
        heat()
        news.append(f"one {dish}")

    return bake


def show() -> list[str]:
    news = ["the oven is cold"]
    bake = sleeping_oven(news)
    bake("pizza")
    bake("pizza")
    return news
