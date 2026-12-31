"""One looks at a note, and one changes the shelf. Is the note right when everybody has gone home?

uv run --frozen scenes.py            plays every order on paper
uv run --frozen scenes.py real       plays the same orders with PostgreSQL and Redis, and compares
"""

import sys
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from itertools import count
from typing import Protocol


class World(Protocol):
    """A shelf with the truth, and one note about it. Every fact is only a number here."""

    def ask(self) -> int:
        """What stands on the shelf?"""

    def change(self) -> int:
        """Puts something new on the shelf, and says what stands there now."""

    def read(self) -> int | str | None:
        """What stands on the note? This can also be the slip of somebody who is still asking."""

    def write(self, answer: int) -> None:
        """Writes a new note, whatever has been there before."""

    def wipe(self) -> None:
        """Now there is no note any more, and no slip either."""

    def read_or_slip(self, name: str) -> int | str | None:
        """What stands there? If there is nothing, I put a slip with my name there."""

    def write_on_slip(self, name: str, answer: int) -> None:
        """Writes the note, but only if my slip is still there."""

    def heard(self) -> int:
        """So many times, the bell has rung for me until now."""

    def write_if_quiet(self, heard: int, answer: int) -> None:
        """Writes the note, but only if the bell has not rung since then."""

    def rings(self) -> bool:
        """Is there a ring that nobody has heard yet?"""

    def listen(self) -> None:
        """Hears the oldest of them, and wipes the note."""


@dataclass
class Paper:
    """The world in five variables."""

    shelf: int = 0
    note: int | str | None = None
    ears: int = 0  # so many rings, we have heard

    def ask(self) -> int:
        return self.shelf

    def change(self) -> int:
        self.shelf += 1
        return self.shelf

    def read(self) -> int | str | None:
        return self.note

    def write(self, answer: int) -> None:
        self.note = answer

    def wipe(self) -> None:
        self.note = None

    def read_or_slip(self, name: str) -> int | str | None:
        before = self.note
        if before is None:
            self.note = name
        return before

    def write_on_slip(self, name: str, answer: int) -> None:
        if self.note == name:
            self.note = answer

    def heard(self) -> int:
        return self.ears

    def write_if_quiet(self, heard: int, answer: int) -> None:
        if self.ears == heard:
            self.note = answer

    def rings(self) -> bool:
        return self.ears < self.shelf  # it rings for every change

    def listen(self) -> None:
        self.ears += 1
        self.wipe()


# Between two steps, somebody else may do something. A step can also say what it waits for.
type Steps = Iterator[Callable[[], bool] | None]
type Way = Callable[[World, str], Steps]


def looks(world: World, name: str) -> Steps:
    """Is there a note? If not, he asks the shelf, and writes one."""
    if world.read() is not None:
        return
    yield None
    answer = world.ask()
    yield None
    world.write(answer)


def looks_with_a_slip(world: World, name: str) -> Steps:
    """If there is no note, he puts a slip there. Whoever finds a slip of somebody else waits."""
    while isinstance(found := world.read_or_slip(name), str):
        yield lambda: not isinstance(world.read(), str)
    if found is not None:
        return
    yield None
    answer = world.ask()
    yield None
    world.write_on_slip(name, answer)


def looks_and_listens(world: World, name: str) -> Steps:
    """Before he asks, he looks how often the bell has rung."""
    heard = world.heard()
    if world.read() is not None:
        return
    yield None
    answer = world.ask()
    yield None
    world.write_if_quiet(heard, answer)


def says_nothing(world: World, name: str) -> Steps:
    """Changes the shelf, and hopes that the note gets too old soon."""
    world.change()
    yield from ()


def wipes_before(world: World, name: str) -> Steps:
    """First the note, and then the shelf."""
    world.wipe()
    yield None
    world.change()


def wipes_after(world: World, name: str) -> Steps:
    """First the shelf, and then the note."""
    world.change()
    yield None
    world.wipe()


def writes_after(world: World, name: str) -> Steps:
    """First the shelf, and then he writes what stands there now."""
    now = world.change()
    yield None
    world.write(now)


def hears(world: World, name: str) -> Steps:
    """Sits beside the note, and waits for one ring."""
    yield world.rings
    world.listen()


# What does each of them do? R looks at the note, W changes something, and B listens to the bell.
WAYS: dict[str, dict[str, Way]] = {
    "says nothing": {"R": looks, "W": says_nothing},
    "wipes the note, then changes": {"R": looks, "W": wipes_before},
    "changes, then wipes the note": {"R": looks, "W": wipes_after},
    "changes, then writes the note": {"R": looks, "W": writes_after},
    "line 3, and the reader has a slip": {"R": looks_with_a_slip, "W": wipes_after},
    "changes, and the shelf rings": {
        "R": looks_and_listens,
        "W": says_nothing,
        "B": hears,
    },
}
CASTS = {
    "one change": "R1 W1 B1",
    "two changes": "R1 W1 W2 B1 B2",
    "two readers": "R1 R2 W1 B1",
}


@dataclass
class Played:
    """What has happened in one order?"""

    order: list[str] = field(default_factory=list)
    shelf: int = 0
    note: int | str | None = None

    @property
    def right(self) -> bool:
        """If there is no note, or only a slip, the next one asks the shelf."""
        return not isinstance(self.note, int) or self.note == self.shelf


def play(
    world: World, way: dict[str, Way], cast: str, choices: list[int], falls: str = ""
) -> tuple[Played, list[int]]:
    """Plays one order. `choices` says who comes next, and then always the first one may go.

    It also gives back how many could have gone at each step, so that we can find all other orders.
    If somebody `falls`, he only does his first step.
    """
    cast_here = [name for name in cast.split() if name[0] in way]
    people = {name: way[name[0]](world, name) for name in cast_here}
    waits: dict[str, Callable[[], bool] | None] = dict.fromkeys(people)
    for name, steps in people.items():
        if name[0] == "B":
            waits[name] = next(steps)  # he sits there from the beginning
    played = Played()
    could: list[int] = []
    while people:
        ready = [name for name in people if (wait := waits[name]) is None or wait()]
        if not ready:
            break  # everybody waits for somebody who has fallen
        turn = choices[len(could)] if len(could) < len(choices) else 0
        could.append(len(ready))
        name = ready[turn]
        played.order.append(name)
        try:
            waits[name] = next(people[name])
        except StopIteration:
            del people[name]
        else:
            if name == falls:
                del people[name]
    played.shelf, played.note = world.ask(), world.read()
    return played, could


def all_orders(
    new: Callable[[], World], way: dict[str, Way], cast: str, falls: str = ""
) -> Iterator[Played]:
    """Every order in which these people can do their steps."""
    choices: list[int] = []
    while True:
        played, could = play(new(), way, cast, choices, falls)
        yield played
        choices += [0] * (len(could) - len(choices))
        while choices and choices[-1] + 1 == could[len(choices) - 1]:
            choices.pop()
        if not choices:
            return
        choices[-1] += 1


def table() -> None:
    """How many orders are there, and after how many of them is the note wrong?"""
    print("so many orders, and after so many of them, the note is wrong\n")
    print(f"{'whoever changes something ...':34}", end="")
    print("".join(f"{name:>16}" for name in [*CASTS, "somebody falls"]))
    for name, way in WAYS.items():
        print(f"{name:34}", end="")
        fallen = (CASTS["one change"], "W1")
        for cast, falls in [*((cast, "") for cast in CASTS.values()), fallen]:
            ends = Counter(one.right for one in all_orders(Paper, way, cast, falls))
            print(f"{f'{ends[False]} of {ends.total()}':>16}", end="")
        print()


def story() -> None:
    """The one order in which a careful colleague loses."""
    says = {
        "R1": iter(["looks: no note", "asks the shelf", "writes the note"]),
        "W1": iter(["changes the shelf", "wipes the note"]),
    }
    way = WAYS["changes, then wipes the note"]
    bad = next(one for one in all_orders(Paper, way, "R1 W1") if not one.right)
    print("\nthe only bad order of line 3")
    for n, name in zip(count(1), bad.order):
        who = "the reader" if name == "R1" else "the colleague"
        print(f"{n}. {who:14}{next(says[name])}")
    print(f"the shelf says {bad.shelf}, and the note says {bad.note}")


if __name__ == "__main__":
    table()
    story()
    if sys.argv[1:] == ["real"]:
        from real import compare

        compare()
