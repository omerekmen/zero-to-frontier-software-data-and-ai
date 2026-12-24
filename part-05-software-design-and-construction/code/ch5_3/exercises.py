"""The programs and numbers behind the answers."""

from arrows import draw, folder_of, reach
from family import museum, price, seat
from wait import worth_it


def night(cents: int) -> int:
    return cents * 125 // 100


def longest_way(modules: int) -> dict[str, set[str]]:
    """Everybody knows everybody who came before. No circle, and no way to know more."""
    names = [str(number) for number in range(modules)]
    return {name: set(names[:place]) for place, name in enumerate(names)}


def who_notices(package: str, module: str) -> list[str]:
    graph = draw(folder_of(package))
    return sorted(name for name in graph if module in reach(graph, name))


if __name__ == "__main__":
    print("6.", price(990, [night, seat, museum]), price(990, [museum, seat, night]))
    print("9.", *who_notices("parts", "parts.tax"))
    print("14.", f"{worth_it(later=6 / 4, carry=10 * 0.2 / 4):.0%}")
