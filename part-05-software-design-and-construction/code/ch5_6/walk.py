"""Plays 330 nights after every step, and counts how many lines have changed."""

import ast
import difflib
from importlib import import_module
from pathlib import Path
from types import CodeType

from cellar import night
from nights import HERE, load, play
from rename import same


class WithoutHints(ast.NodeTransformer):
    """Types are for people and for mypy. The program itself does not look at them."""

    def visit_arg(self, node: ast.arg) -> ast.arg:
        node.annotation = None
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        node.returns = None
        return self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.Assign | None:
        return ast.Assign([node.target], node.value) if node.value else None

    def visit_TypeAlias(self, node: ast.TypeAlias) -> None:
        return None


def instructions(file: Path) -> CodeType:
    tree = WithoutHints().visit(ast.parse(file.read_text()))
    for node in ast.walk(
        tree
    ):  # a class knows its line, so all of them get the same one
        if "lineno" in node._attributes:
            node.lineno, node.col_offset = 1, 0  # type: ignore[attr-defined]
    return compile(tree, "", "exec")


def proven(old: Path, new: Path) -> bool:
    """Are the instructions still the same? Then we need no nights at all."""
    return same(instructions(old), instructions(new))


def changed(old: Path, new: Path) -> int:
    """How many lines are different, new, or gone."""
    a, b = (file.read_text().splitlines() for file in (old, new))
    blocks = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    return sum(max(j - i, n - m) for kind, i, j, m, n in blocks if kind != "equal")


def main() -> None:
    nights = [list(load(HERE / f"{name}.txt")) for name in ("november", "invented")]
    before = Path(night.__file__)
    for file in sorted((HERE / "steps").glob("*.py")):
        program = import_module(f"steps.{file.stem}")
        green = [sum(play(program, one) == was for one, was in some) for some in nights]
        print(
            f"{file.stem}: {changed(before, file):2} lines, "
            f"{green[0]:2} of 30, {green[1]:3} of 300"
            + ("  proven" if proven(before, file) else "")
        )
        before = file


if __name__ == "__main__":
    main()
