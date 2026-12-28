"""A change brings new names into the house. Does anybody here know them?

Please do not install any of the strange ones. We have invented them, and tomorrow, somebody could own them.
"""

import ast
import sys
from functools import cache

OURS = {"rides"}
# These stand in our lock file.
KNOWN = {"httpx", "numpy", "polars", "pydantic", "pytest", "sqlalchemy"}

CHANGE = """
import csv
import numpy
import pydentic
from rides.prices import price
from rides_waiting_fees import fee_with_free_minutes
"""


@cache
def steps(one: str, two: str) -> int:
    """How many letters have to be added, taken away or changed (chapter 4.12)."""
    if not one or not two:
        return len(one) + len(two)
    return min(
        steps(one[1:], two) + 1,
        steps(one, two[1:]) + 1,
        steps(one[1:], two[1:]) + (one[0] != two[0]),
    )


def imported(program: str) -> list[str]:
    names = []
    for node in ast.walk(ast.parse(program)):
        if isinstance(node, ast.Import):
            names += [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.append(node.module.split(".")[0])
    return names


def look(name: str) -> str:
    if name in sys.stdlib_module_names:
        return "it comes with Python"
    if name in OURS:
        return "it is ours"
    if name in KNOWN:
        return "it stands in our lock file"
    near = min(KNOWN, key=lambda known: (steps(name, known), known))
    if steps(name, near) <= 2:
        return f"STOP: nobody knows it, but it looks like {near}. A slip, or a trap?"
    return "STOP: nobody knows it. Who told it that this exists?"


def main() -> None:
    for name in imported(CHANGE):
        print(f"{name:20} {look(name)}")


if __name__ == "__main__":
    main()
