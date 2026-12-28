"""Is the picture still true? Compares its arrows with the imports of the program.

python3.15 drift.py                  the map that lies in this folder
python3.15 drift.py --from-memory    the one that Lena drew from memory
"""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

import zoom

HERE = Path(__file__).parent
HOUSE = "Rides/Program/"

type Arrows = set[tuple[str, str]]


def drawn(everything: zoom.Map) -> Arrows:
    """All arrows from one room of our program to another one."""
    ends = {arrow[:2] for arrow in everything.arrows}
    return {
        (start.removeprefix(HOUSE), end.removeprefix(HOUSE))
        for start, end in ends
        if start.startswith(HOUSE) and end.startswith(HOUSE)
    }


def built(folder: Path) -> Arrows:
    """Who really imports whom?"""
    return {
        (file.stem, room) for file in folder.glob("[!_]*.py") for room in imports(file)
    }


def imports(file: Path) -> Iterator[str]:
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            yield from (
                [node.module] if node.module else [name.name for name in node.names]
            )


def compare(picture: Arrows, program: Arrows) -> list[str]:
    missing = [
        f"the picture does not show    {a} -> {b}" for a, b in sorted(program - picture)
    ]
    gone = [
        f"the program does not have    {a} -> {b}" for a, b in sorted(picture - program)
    ]
    return missing + gone or [f"{len(program)} arrows, and the picture is true"]


def main(words: list[str]) -> None:
    picture = drawn(zoom.load())
    if words == ["--from-memory"]:
        picture = picture - {("orders", "post")} | {("bills", "post")}
    print(*compare(picture, built(HERE / "rides")), sep="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
