"""What is left of the 23 patterns? Counts types and lines in all three versions."""

import ast
import csv
import re
from pathlib import Path
from typing import NamedTuple

from cafe import PATTERNS

RUST = Path("patterns/src/cafe")


def classes(source: str) -> int:
    return sum(isinstance(node, ast.ClassDef) for node in ast.walk(ast.parse(source)))


def lines(source: str) -> int:
    """Lines of code, without comments, imports, and the scene in show()."""
    tree = ast.parse(source)
    counted: set[int] = set()
    for node in tree.body:
        is_import = isinstance(node, ast.Import | ast.ImportFrom)
        if not is_import and getattr(node, "name", "") != "show":
            counted.update(range(node.lineno, (node.end_lineno or 0) + 1))
    for part in ast.walk(tree):
        match part:
            case ast.Expr(ast.Constant(str())):
                counted -= set(range(part.lineno, (part.end_lineno or 0) + 1))
    return sum(bool(source.splitlines()[number - 1].strip()) for number in counted)


def rust_types(source: str) -> int:
    found = re.findall(r"^(?:pub )?(?:struct|enum|trait) \w+", source, re.MULTILINE)
    return len(found)


class Row(NamedTuple):
    pattern: str
    classes_1994: int
    classes_today: int
    types_rust: int
    lines_1994: int
    lines_today: int

    def text(self) -> str:
        first, *numbers = self
        return f"{first:25}" + "".join(f"{number:8}" for number in numbers)


def count(name: str) -> Row:
    classic = Path(f"classic/{name}.py").read_text()
    today = Path(f"today/{name}.py").read_text()
    return Row(
        name.replace("_", " "),
        classes(classic),
        classes(today),
        rust_types((RUST / f"{name}.rs").read_text()),
        lines(classic),
        lines(today),
    )


if __name__ == "__main__":
    rows = [count(name) for name in PATTERNS]
    with Path("count.csv").open("w", newline="") as file:
        table = csv.writer(file)
        table.writerow(Row._fields)
        table.writerows(rows)

    print("                          classes          types   lines of Python")
    print("                            1994   today    Rust    1994   today")
    for row in rows:
        print(row.text())
    sums = [sum(column) for column in list(zip(*rows, strict=True))[1:]]
    print(f"{'together':25}" + "".join(f"{number:8}" for number in sums))
    print("patterns without any class today:", sum(r.classes_today == 0 for r in rows))
    print("patterns without any type in Rust:", sum(r.types_rust == 0 for r in rows))
