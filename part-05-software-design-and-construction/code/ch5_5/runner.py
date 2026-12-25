"""A small pytest: finds the tests in a file, runs them, and shows both sides of a red one."""

import ast
import sys
from pathlib import Path
from typing import Any


class ShowBothSides(ast.NodeTransformer):
    """`assert a == b` remembers both values, and says them if they are different."""

    def visit_Assert(self, node: ast.Assert) -> ast.Assert:
        if isinstance(node.test, ast.Compare):
            node.test.left = remember("left", node.test.left)
            node.test.comparators = [remember("right", node.test.comparators[0])]
            node.msg = ast.parse("f'{left} and {right}'", mode="eval").body
        return node


def remember(name: str, value: ast.expr) -> ast.expr:
    return ast.NamedExpr(ast.Name(name, ast.Store()), value)


def rewrite(path: Path) -> ast.Module:
    tree: ast.Module = ShowBothSides().visit(ast.parse(path.read_text()))
    return ast.fix_missing_locations(tree)


def run(path: Path) -> list[str]:
    module: dict[str, Any] = {}
    exec(compile(rewrite(path), path, "exec"), module)  # noqa: S102 - our own tests
    problems = []
    for name, test in module.items():
        if name.startswith("test_"):
            try:
                test()
            except Exception as problem:  # noqa: BLE001 - the next test must run, too
                problems.append(f"{name}: {type(problem).__name__}: {problem}")
    return problems


if __name__ == "__main__":
    file = Path(sys.argv[-1])
    if "--show" in sys.argv:
        print(ast.unparse(rewrite(file)))
    else:
        print("\n".join(run(file)) or "green")
