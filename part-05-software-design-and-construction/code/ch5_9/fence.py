"""A guard for the rooms in a house: use the front door, and keep out of other people's tables."""

import ast
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
TABLE = re.compile(r"\b(?:FROM|JOIN|INTO|UPDATE|EXISTS)\s+(\w+)")

type Files = dict[str, str]  # "billing/books.py" and its text


def read(folder: Path) -> Files:
    return {
        path.relative_to(folder).as_posix(): path.read_text()
        for path in sorted(folder.rglob("*.py"))
    }


def imports(tree: ast.Module, file: str) -> Iterator[tuple[int, list[str]]]:
    """Every import from another part, as a path: `from ..billing.books import Books` becomes
    ["billing", "books"]."""
    here = file.split("/")[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            start = here[: len(here) - node.level + 1]
            yield node.lineno, [*start, *(node.module or "").split(".")]


def tables(tree: ast.Module) -> Iterator[tuple[int, str]]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for name in TABLE.findall(node.value):
                yield node.lineno, name


def remarks(files: Files, fence: dict[str, Any]) -> Iterator[str]:
    owner = {table: part for part, rules in fence.items() for table in rules["tables"]}
    for file, text in files.items():
        me, tree = file.split("/")[0], ast.parse(text)
        for line, path in imports(tree, file):
            other = path[0]
            if other == me or other not in fence:
                continue
            if len(path) > 1:
                yield f"{file}, line {line}: this is the back door of {other}"
            elif me in fence and other not in fence[me]["asks"]:
                yield f"{file}, line {line}: {me} may not ask {other}"
        for line, table in tables(tree):
            if owner.get(table, me) != me:
                yield f"{file}, line {line}: the table {table} belongs to {owner[table]}"


OSCAR = {
    "booking/__init__.py": "from ..billing.books import Books\n",
    "post/__init__.py": "from ..booking import Booking\n",
    "maps/streets.py": 'DEBTS = "SELECT sum(cents) FROM bills WHERE guest = ?"\n',
}


def main() -> None:
    files = read(HERE / "rides")
    fence = tomllib.loads((HERE / "fence.toml").read_text())
    print(f"{len(files)} files, {len(list(remarks(files, fence)))} remarks")
    print("\nand with three shortcuts by Oscar")
    for file, shortcut in OSCAR.items():
        files[file] = shortcut + files[file]
    for remark in remarks(files, fence):
        print(f"  {remark}")


if __name__ == "__main__":
    main()
