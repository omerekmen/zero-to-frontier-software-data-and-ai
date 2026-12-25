"""Breaks a program on purpose, in one small place at a time."""

import ast
import re
from collections.abc import Iterator
from typing import NamedTuple

SWAPS: dict[type[ast.AST], type[ast.AST]] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
    ast.Add: ast.Sub,
    ast.Sub: ast.Add,
    ast.Mult: ast.FloorDiv,
    ast.FloorDiv: ast.Mult,
    ast.And: ast.Or,
    ast.Or: ast.And,
}


class Mutant(NamedTuple):
    old: str
    new: str
    program: str

    def __str__(self) -> str:
        """What is different, as in `or -> and`."""
        if self.new == "None":
            return "left out"
        words = (re.findall(r"\w+|[^\w\s]+", line) for line in (self.old, self.new))
        return next(f"{a} -> {b}" for a, b in zip(*words, strict=True) if a != b)


def change(node: ast.AST) -> bool:
    """Breaks this piece, if it knows how."""
    match node:
        case ast.Constant(value=bool(old)):
            node.value = not old
        case ast.Constant(value=int(old)):
            node.value = old + 1
        case ast.BinOp(op=op) | ast.BoolOp(op=op) if type(op) in SWAPS:
            node.op = SWAPS[type(op)]()  # type: ignore[assignment]
        case ast.Compare(ops=[op]) if type(op) in SWAPS:
            node.ops = [SWAPS[type(op)]()]  # type: ignore[list-item]
        case ast.Expr(value=ast.Call()):  # a line that only calls something is left out
            node.value = ast.Constant(None)
        case _:
            return False
    return True


def mutants(source: str) -> Iterator[Mutant]:
    """All programs that differ from this one in a single place."""
    whole = ast.unparse(ast.parse(source))
    for number, _ in enumerate(ast.walk(ast.parse(whole))):
        tree = ast.parse(whole)
        if change(list(ast.walk(tree))[number]):
            broken = ast.unparse(tree)
            pairs = zip(whole.splitlines(), broken.splitlines(), strict=True)
            old, new = next(pair for pair in pairs if pair[0] != pair[1])
            yield Mutant(old.strip(), new.strip(), broken)
