"""Four ways to rename a variable, tried on the standard library of Python."""

import ast
import csv
import os
import random
import re
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from symtable import SymbolTable

from nights import HERE
from rename import Refused, functions, rename, same

FILES = sorted(Path(os.__file__).parent.glob("*.py"))
NEW = "brand_new_name"
WAYS = ("all letters", "whole words", "in the function", "our tool")
RESULTS = ("the same", "another program", "no program", "refused")


def variables(file: Path) -> list[tuple[Path, int, str]]:
    """All variables of all functions, but no parameters."""
    return [
        (file, number, symbol.get_name())
        for number, table in enumerate(functions(file.read_text()))
        for symbol in table.get_symbols()
        if symbol.is_local() and not symbol.is_parameter()
    ]


def words(text: str, old: str) -> str:
    return re.sub(rf"\b{re.escape(old)}\b", NEW, text)


def function_of(
    source: str, table: SymbolTable
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """The place in the tree that belongs to this table."""
    wanted = (table.get_name(), table.get_lineno())
    return next(
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        and (node.name, node.lineno) == wanted
    )


def in_function(source: str, table: SymbolTable, old: str) -> str:
    """Search and replace, but only from the first to the last line of the function."""
    function = function_of(source, table)
    lines = source.splitlines(keepends=True)
    first, last = function.lineno - 1, function.end_lineno
    middle = words("".join(lines[first:last]), old)
    return "".join(lines[:first]) + middle + "".join(lines[last:])


def origin(source: str, table: SymbolTable, name: str) -> str:
    """Where does a name come from, if it does not come from a `=`?"""
    for node in ast.walk(function_of(source, table)):
        match node:
            case ast.alias() if name in (node.asname, node.name.split(".")[0]):
                return "import"
            case ast.ExceptHandler() if node.name == name:
                return "except ... as"
            case ast.FunctionDef() | ast.ClassDef() if node.name == name:
                return "a function or a class inside"
    return "only the name matters"


def attempt(variable: tuple[Path, int, str]) -> tuple[list[str], str]:
    """What has become of the program after each way, and why our tool has refused."""
    file, number, old = variable
    source = file.read_text()
    table = functions(source)[number]
    before, results, why = compile(source, "", "exec"), [], ""
    ways: list[Callable[[], str]] = [
        lambda: source.replace(old, NEW),
        lambda: words(source, old),
        lambda: in_function(source, table, old),
        lambda: rename(source, table, old, NEW),
    ]
    for change in ways:
        try:
            after = compile(change(), "", "exec")
            results.append("the same" if same(before, after) else "another program")
        except SyntaxError:
            results.append("no program")
        except Refused as reason:
            results.append("refused")
            why = str(reason)
            if "the same any more" in why:
                why += f": {origin(source, table, old)}"
    return results, why


def main() -> None:
    every = [variable for file in FILES for variable in variables(file)]
    drawn = random.Random(1).sample(every, 1000)
    with ProcessPoolExecutor() as pool:
        attempts = list(pool.map(attempt, drawn, chunksize=20))
    print(f"{len(FILES)} files, {len(every):,} variables, 1,000 of them drawn by lot")
    print(" " * 16 + "".join(f"{result:>17}" for result in RESULTS))
    rows = []
    for column, way in enumerate(WAYS):
        count = Counter(results[column] for results, _ in attempts)
        rows.append((way, *(count[result] for result in RESULTS)))
        print(f"{way:16}" + "".join(f"{count[result]:17}" for result in RESULTS))
    print("\nwhy our tool has refused:")
    whys = Counter(why.partition(": ")[0] for _, why in attempts if why)
    details = Counter(why for _, why in attempts if ": " in why)
    for why, number in whys.most_common():
        print(f"{number:4} {why}")
        for detail, part in details.most_common():
            if detail.startswith(why):
                print(f"{part:8} {detail.partition(': ')[2]}")
    with open(HERE / "careful.csv", "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerows([("way", *RESULTS), *rows])


if __name__ == "__main__":
    main()
