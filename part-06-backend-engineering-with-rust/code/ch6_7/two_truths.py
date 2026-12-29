"""The same fact stands on two shelves. Are they still the same when everybody has gone home?

uv run --frozen two_truths.py
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import permutations

type Steps = Iterator[None]


@dataclass
class Shelf:
    """One place, and the number of the change that stands there."""

    place: str = "box 1"
    change: int = 0


def tell_both(place: str, truth: Shelf, search: Shelf) -> Steps:
    """Writes first here, and then there. In between, somebody else may do something."""
    truth.place = place
    yield
    search.place = place
    yield


def tell_the_number(place: str, truth: Shelf, search: Shelf) -> Steps:
    """The first shelf counts its changes. The second one only takes what is newer."""
    truth.place, truth.change = place, truth.change + 1
    mine = truth.change
    yield
    if mine > search.change:
        search.place, search.change = place, mine
    yield


def all_orders(
    way: Callable[[str, Shelf, Shelf], Steps],
) -> Iterator[tuple[tuple[str, ...], Shelf, Shelf]]:
    """Nuno and Ben do two steps each, in every order that is possible."""
    for order in sorted(
        set(permutations(["Nuno", "Nuno", "Ben", "Ben"])), reverse=True
    ):
        truth, search = Shelf(), Shelf()
        both = {
            "Nuno": way("box 4", truth, search),
            "Ben": way("box 9", truth, search),
        }
        for name in order:
            next(both[name])
        yield order, truth, search


if __name__ == "__main__":
    print(
        "Nuno says box 4, and Ben says box 9. Each of them tells PostgreSQL first, and then the search.\n"
    )
    print(
        f"{'who does the next step?':28}{'PostgreSQL':>12}{'search':>10}{'with numbers':>16}"
    )
    for told, better in zip(all_orders(tell_both), all_orders(tell_the_number)):
        order, truth, search = told
        names = " ".join(f"{name:6}" for name in order)
        wrong = "" if truth.place == search.place else "   for ever"
        print(
            f"{names:28}{truth.place:>12}{search.place:>10}{better[2].place:>16}{wrong}"
        )
