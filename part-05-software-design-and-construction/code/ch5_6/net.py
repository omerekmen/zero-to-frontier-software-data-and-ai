"""How good is our net? Builds small mistakes into the old program, and plays the nights."""

import csv
import random
import sys
from collections.abc import Iterable
from functools import partial
from pathlib import Path
from types import ModuleType

from cellar import night as old
from nights import HERE, Answer, Night, load, play

sys.path.append(str(HERE.parent / "ch5_5"))
from lines import lines_of, lines_that_run
from mutants import Mutant, mutants

FILE = Path(old.__file__)


def module(text: str) -> ModuleType:
    """Turns a text into a program that can be played."""
    made = ModuleType("made")
    exec(compile(text, "made", "exec"), made.__dict__)  # noqa: S102 - our own text
    return made


def notices(program: ModuleType, night: Night, answer: Answer) -> bool:
    """Does this night tell a program from the old one?"""
    try:
        return play(program, night) != answer
    except Exception:  # noqa: BLE001 - a crash is noticed, too
        return True


def mistakes() -> list[tuple[Mutant, ModuleType]]:
    text = FILE.read_text().split("\n\nif __name__")[0]
    return [(mutant, module(mutant.program)) for mutant in mutants(text)]


def together(sets: Iterable[set[int]]) -> set[int]:
    return set().union(*sets)


def main() -> None:
    broken = mistakes()
    nights = [load(HERE / "november.txt"), load(HERE / "invented.txt")]
    seen = [
        [{n for n, (_, p) in enumerate(broken) if notices(p, *one)} for one in several]
        for several in nights
    ]
    lines = lines_of(old.go.__code__) - {old.go.__code__.co_firstlineno}
    for one, _ in load(HERE / "november.txt"):
        ran = lines_that_run([str(FILE)], partial(play, old, one))
        lines -= ran[str(FILE)]
    print(f"lines that November never runs through: {len(lines)}")
    for name, sets in zip(("30 nights of November", "300 invented"), seen, strict=True):
        print(f"{name}: {len(together(sets))} of {len(broken)} mistakes noticed")
    for number, (mutant, _) in enumerate(broken):
        if number not in together(seen[0]):
            who = "invented nights" if number in together(seen[1]) else "nobody"
            print(f"  {mutant.old:14} {mutant!s:10} {who}")
    dice = random.Random(6)
    rows = []
    for size in (1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 70, 100, 150, 200, 300):
        draws = [dice.sample(seen[1], size) for _ in range(500)]
        found = sum(len(together(draw)) for draw in draws) / len(draws)
        rows.append((size, round(found, 1)))
    print("nights   " + "".join(f"{size:6}" for size, _ in rows))
    print("mistakes " + "".join(f"{found:6}" for _, found in rows))
    with open(HERE / "net.csv", "w", newline="") as out:
        csv.writer(out, lineterminator="\n").writerows([("nights", "mistakes"), *rows])


if __name__ == "__main__":
    main()
