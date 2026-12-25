"""Gives a variable a new name, and proves that nothing else has changed.

python rename.py FILE FUNCTION OLD=NEW...
"""

import ast
import keyword
import sys
from collections.abc import Iterator
from itertools import zip_longest
from pathlib import Path
from symtable import SymbolTable, symtable
from types import CodeType


class Refused(Exception):
    """The tool is not sure, so it does nothing."""


def inside(table: SymbolTable) -> Iterator[SymbolTable]:
    """All functions and classes of a program, also the inner ones."""
    for child in table.get_children():
        yield child
        yield from inside(child)


def check(table: SymbolTable, old: str, new: str) -> None:
    """Everything that must be true before we touch a single letter."""
    if not new.isidentifier() or keyword.iskeyword(new):
        raise Refused("the new name is no name at all")
    if old not in table.get_identifiers() or not table.lookup(old).is_local():
        raise Refused("this function has no such variable")
    if table.lookup(old).is_parameter():
        raise Refused("a parameter belongs to the callers, too")
    if new in table.get_identifiers():
        raise Refused("the new name already means something here")
    if any({old, new} & set(child.get_identifiers()) for child in inside(table)):
        raise Refused("a function inside of this one uses the same name")
    if {"locals", "vars", "eval", "exec"} & set(table.get_identifiers()):
        raise Refused("this function can look up its own names")


def replace(source: str, function: ast.AST, old: str, new: str) -> str:
    """Changes the text only where the variable stands, from the end to the beginning."""
    lines = source.encode().splitlines(keepends=True)
    found = [n for n in ast.walk(function) if isinstance(n, ast.Name) and n.id == old]
    for name in sorted(found, key=lambda n: (n.lineno, n.col_offset), reverse=True):
        line = lines[name.lineno - 1]
        after = name.col_offset + len(old.encode())
        lines[name.lineno - 1] = line[: name.col_offset] + new.encode() + line[after:]
    return b"".join(lines).decode()


def same(a: object, b: object) -> bool:
    """The same instructions and the same values. Only names of variables may differ."""
    if isinstance(a, frozenset) and isinstance(b, frozenset):
        return sorted(map(repr, a)) == sorted(map(repr, b))  # a set has no order
    if not (isinstance(a, CodeType) and isinstance(b, CodeType)):
        return type(a) is type(b) and repr(a) == repr(b)
    return (
        a.co_code == b.co_code
        and a.co_names == b.co_names
        and len(a.co_varnames) == len(b.co_varnames)
        and a.co_exceptiontable == b.co_exceptiontable
        and all(same(x, y) for x, y in zip_longest(a.co_consts, b.co_consts))
    )


def rename(source: str, table: SymbolTable, old: str, new: str) -> str:
    check(table, old, new)
    function = next(
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        and (node.name, node.lineno) == (table.get_name(), table.get_lineno())
    )
    changed = replace(source, function, old, new)
    if not same(compile(source, "", "exec"), compile(changed, "", "exec")):
        raise Refused("the program would not be the same any more")
    return changed


def functions(source: str) -> list[SymbolTable]:
    """Every function with a name, so no `lambda`."""
    tables = inside(symtable(source, "", "exec"))
    return [
        t for t in tables if t.get_type() == "function" and t.get_name().isidentifier()
    ]


def main() -> None:
    file, name, *pairs = sys.argv[1:]
    source = Path(file).read_text()
    for pair in pairs:
        old, new = pair.split("=")
        table = next(t for t in functions(source) if t.get_name() == name)
        try:
            source = rename(source, table, old, new)
        except Refused as reason:
            print(f"{old} stays as it is: {reason}", file=sys.stderr)
    print(source, end="")


if __name__ == "__main__":
    main()
