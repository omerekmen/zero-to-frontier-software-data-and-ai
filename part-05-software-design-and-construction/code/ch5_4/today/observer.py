"""Observer. Free to change: who wants to know."""

from collections.abc import Callable

type Buzzer = Callable[[str], None]


def bake(dish: str, buzzers: list[Buzzer]) -> None:
    for buzz in buzzers:
        buzz(dish)


def show() -> list[str]:
    news: list[str] = []
    buzzers: list[Buzzer] = [
        lambda dish: news.append(f"ana hears: the {dish} is ready"),
        lambda dish: news.append(f"ben hears: the {dish} is ready"),
    ]
    bake("pizza", buzzers)
    return news
