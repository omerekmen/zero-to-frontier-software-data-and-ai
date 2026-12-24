"""python3.15 -m exam.shelves: which shelf keeps which promise?"""

import tempfile
from collections.abc import Callable
from pathlib import Path

from exam import first_try, second_try
from exam.questions import QUESTIONS, passes
from parts.needs import Shelf
from parts.text_shelf import TextShelf

type Maker = Callable[[Path], Shelf]

FIRST_TRY: dict[str, Maker] = {
    "text": lambda folder: TextShelf(folder / "rides.txt"),
    "database": lambda folder: first_try.DatabaseShelf(folder / "rides.db"),
    "memory": lambda _: first_try.MemoryShelf(),
}
SECOND_TRY: dict[str, Maker] = {
    "text": lambda folder: second_try.TextShelf(folder / "rides.txt"),
    "database": lambda folder: second_try.DatabaseShelf(folder / "rides.db"),
    "memory": lambda _: second_try.MemoryShelf(),
}


def exam(make: Maker) -> list[bool]:
    """Every question gets a new shelf in a new folder."""
    marks = []
    for question in QUESTIONS:
        with tempfile.TemporaryDirectory() as name:
            marks.append(passes(question, make(Path(name))))
    return marks


if __name__ == "__main__":
    for title, makers in (("first try", FIRST_TRY), ("second try", SECOND_TRY)):
        print(f"{title:32}" + "".join(f"{name:>10}" for name in makers))
        marks = [exam(make) for make in makers.values()]
        for place, question in enumerate(QUESTIONS):
            words = question.__name__.replace("_", " ")
            row = ["yes" if column[place] else "NO" for column in marks]
            print(f"  {words:30}" + "".join(f"{mark:>10}" for mark in row))
