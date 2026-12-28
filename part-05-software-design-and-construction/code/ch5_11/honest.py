"""Does a page show the code that is really there? Compares its blocks with the files.

Usage: python3.15 honest.py PAGE FOLDER

A block is honest if all of its lines stand in one of the files, one below the other.
A line with three points (`# ...`) means that something is left out here.
"""

import difflib
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

FENCE = re.compile(r"^( *)(`{3,})(\w*)[^\n`]*\n(.*?)^\1\2`*$", re.MULTILINE | re.DOTALL)
LEFT_OUT = re.compile(r"\s*(#|//|--)?\s*(\.\.\.|…)\s*")
NOT_CODE = {"math", "latex"}


class Block(NamedTuple):
    line: int
    language: str
    lines: list[str]


def blocks(page: str) -> Iterator[Block]:
    for found in FENCE.finditer(page):
        indent, _, language, text = found.groups()
        lines = [line.removeprefix(indent).rstrip() for line in text.splitlines()]
        if language not in NOT_CODE and any(lines):
            yield Block(page.count("\n", 0, found.start()) + 1, language, lines)


def pieces(lines: list[str]) -> Iterator[list[str]]:
    """Cuts a block where something is left out. Empty lines at the ends do not count."""
    piece: list[str] = []
    for line in [*lines, "..."]:
        if not LEFT_OUT.fullmatch(line):
            piece.append(line)
            continue
        text = "\n".join(piece).strip("\n")
        if text:
            yield text.split("\n")
        piece = []


def inside(piece: list[str], file: list[str], start: int = 0) -> int | None:
    """The line after this piece in the file. The piece may be moved to the right."""
    for place in range(start, len(file) - len(piece) + 1):
        moved = len(file[place]) - len(piece[0])
        if moved < 0 or file[place].strip() != piece[0].strip():
            continue
        shifted = [" " * moved + line if line else "" for line in piece]
        if file[place : place + len(piece)] == shifted:
            return place + len(piece)
    return None


def where(block: Block, files: dict[str, list[str]]) -> str | None:
    """The first file that contains all pieces of this block, in this order."""
    for name, file in files.items():
        place: int | None = 0
        for piece in pieces(block.lines):
            place = inside(piece, file, place or 0)
            if place is None:
                break
        else:
            return name
    return None


def nearest(block: Block, files: dict[str, list[str]]) -> str:
    """Which file is most like this block, and which line is different?"""
    known = {name: {line.strip() for line in file} for name, file in files.items()}
    lines = [line.strip() for line in block.lines if line.strip()]
    name = max(known, key=lambda name: sum(line in known[name] for line in lines))
    odd = [line for line in lines if line not in known[name]]
    if len(odd) == len(lines):
        return "nothing like it"
    if not odd:
        return f"like {name}, but in another order"
    close = difflib.get_close_matches(odd[0], known[name], n=1, cutoff=0.6)
    return f"like {name}, but it says {odd[0]!r}" + (
        f" and not {close[0]!r}" if close else ""
    )


def shelf(folder: Path) -> dict[str, list[str]]:
    """All text files of the folder, by their name."""
    files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file() and not {"target", "__pycache__"} & set(path.parts):
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            files[str(path.relative_to(folder))] = [
                line.rstrip() for line in text.splitlines()
            ]
    return files


def main(page: Path, folder: Path) -> int:
    files = shelf(folder)
    found = [
        (block, where(block, files))
        for block in blocks(page.read_text(encoding="utf-8"))
    ]
    for block, name in found:
        if name is None:
            print(f"line {block.line}: {nearest(block, files)}")
    honest = sum(name is not None for _, name in found)
    print(f"{honest} of {len(found)} blocks stand in a file")
    return len(found) - honest


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])) > 0)
