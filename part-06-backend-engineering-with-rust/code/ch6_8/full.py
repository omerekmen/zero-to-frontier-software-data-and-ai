"""A full room gives every note the same time. So we can calculate its hits, and need no program for it.

uv run --frozen full.py FOLDER           FOLDER gets the million rides as a stream for `room.rs`
"""

import random
import sys
from collections import Counter, OrderedDict
from collections.abc import Callable, Sequence
from math import exp, sqrt
from pathlib import Path

from board import HERE

sys.path.append(str(HERE.parent / "ch6_5"))

from year import RIDES, rides

type Part = Callable[[float], float]


def renewed(x: float) -> float:
    """Every question gives a note its whole time again. Will it be there for the next one?"""
    return 1 - exp(-x)


def not_renewed(x: float) -> float:
    """A note lives for its time, no matter how often somebody asks for it."""
    return x / (1 + x)


def formula(often: Sequence[float], room: int, part: Part) -> tuple[float, float]:
    """We look for the time in which exactly so many notes are here. Then we know the misses.

    `often` says for each page: of all questions, this part is for it. Time is counted in questions.
    """
    low, high = 0.0, 1e9
    for _ in range(100):
        time = (low + high) / 2
        here = sum(part(one * time) for one in often)
        low, high = (time, high) if here < room else (low, time)
    return high, 100 * (1 - sum(one * part(one * high) for one in often))


def played(stream: Sequence[int], room: int, moves: bool) -> float:
    """The same with a real room. If a note `moves` after a question, this is LRU, if not, FIFO."""
    here: OrderedDict[int, None] = OrderedDict()
    missed = 0
    for page in stream:
        if page not in here:
            missed += 1
            here[page] = None
            if len(here) > room:
                here.popitem(last=False)
        elif moves:
            here.move_to_end(page)
    return 100 * missed / len(stream)


def rooms(stream: Sequence[int]) -> None:
    """For three rooms and two ways: the formula, and the played one."""
    often = [times / len(stream) for times in Counter(stream).values()]
    print("the million rides of our year: of 100 questions, so many find no note\n")
    print(
        f"{'':12}{'longest quiet goes (LRU)':^36}{'first in goes (FIFO)':^36}".rstrip()
    )
    print(f"{'room for':>10}" + 2 * f"{'time':>16}{'formula':>10}{'played':>10}")
    for room in (100, 1_000, 3_000):
        print(f"{room:>10,}", end="")
        for part, moves in ((renewed, True), (not_renewed, False)):
            time, misses = formula(often, room, part)
            hours = time / RIDES * 365 * 24
            print(
                f"{hours:>14.1f} h{misses:>10.1f}{played(stream, room, moves):>10.1f}",
                end="",
            )
        print()


def best(walk: float, asks: float, changes: float, price: float) -> None:
    """What costs less: more walks, or more wrong answers? Both in microseconds of work."""

    def costs(time: float) -> tuple[float, float]:
        """One second, for the walks, and for the wrong answers."""
        questions, wrong = (
            asks * time,
            1 - (1 - exp(-changes * time)) / (changes * time),
        )
        return asks * walk / (1 + questions), asks * questions / (
            1 + questions
        ) * wrong * price

    print(
        f"\na walk costs {walk:,.0f} µs, and a wrong answer {price} µs; {asks:.0f} questions a second"
    )
    print("what does one second cost?\n")
    print(f"{'good for':>10}{'the walks':>14}{'wrong answers':>18}{'together':>12}")
    for time in (4, 9, 17, 34, 68, 136, 272, 544):
        walks, wrong = costs(time)
        print(
            f"{time:>8} s{walks:>11,.0f} µs{wrong:>15,.0f} µs{walks + wrong:>9,.0f} µs"
        )
    quick = sqrt(2 * walk / (asks * changes * price))
    found = min((sum(costs(time / 10)), time / 10) for time in range(10, 10_000))[1]
    print(f"\nthe best time: {quick:.0f} s by the formula, {found:.0f} s by trying")


if __name__ == "__main__":
    stream = [guest for _, guest, _, _ in rides(random.Random(65))]
    if folder := sys.argv[1:]:
        Path(folder[0]).mkdir(parents=True, exist_ok=True)
        (Path(folder[0]) / "guests.txt").write_text(
            "".join(f"{one}\n" for one in stream)
        )
    rooms(stream)
    best(walk=12_000, asks=200, changes=900 / 86_400, price=10)
