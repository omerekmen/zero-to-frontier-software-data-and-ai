"""What must a reader keep in mind? Six numbers for every version of the same program."""

import ast
from collections.abc import Iterator
from pathlib import Path

HERE = Path(__file__).parent
VERSIONS = {
    "old": "old.py",
    "1 names": "steps/step_1_names.py",
    "2 numbers": "steps/step_2_numbers.py",
    "3 leave early": "steps/step_3_leave_early.py",
    "4 functions": "steps/step_4_functions.py",
    "finished": "invoice.py",
}
WELL_KNOWN = (0, 1, 100)
BLOCKS = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.Match)


def functions(tree: ast.AST) -> list[ast.FunctionDef]:
    return [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]


def length(node: ast.stmt) -> int:
    return (node.end_lineno or node.lineno) - node.lineno + 1


def column(node: ast.AST) -> int | None:
    return getattr(node, "col_offset", None)


def depth(node: ast.AST) -> int:
    """How many blocks stand inside of each other? An elif stands beside its if."""
    inner = 0
    for child in ast.iter_child_nodes(node):
        is_elif = isinstance(node, ast.If) and node.orelse == [child]
        beside = is_elif and column(child) == column(node)
        inner = max(inner, depth(child) - beside)
    return inner + isinstance(node, BLOCKS)


def lives(function: ast.FunctionDef) -> dict[str, tuple[int, int]]:
    """From which line until which line must a reader remember each name?"""
    seen: dict[str, list[int]] = {}
    for node in ast.walk(function):
        if isinstance(node, ast.arg):
            seen.setdefault(node.arg, []).append(node.lineno)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            seen.setdefault(node.id, []).append(node.lineno)
    for node in ast.walk(function):
        if isinstance(node, ast.Name) and node.id in seen:
            seen[node.id].append(node.lineno)
    for node in ast.walk(function):
        # x[3] has no name of its own, so the reader must remember what is in there.
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            place = node.slice.value if isinstance(node.slice, ast.Constant) else None
            if isinstance(place, int) and node.value.id in seen:
                begin = min(seen[node.value.id])
                seen.setdefault(ast.unparse(node), [begin]).append(node.lineno)
    for loop in ast.walk(function):
        if isinstance(loop, ast.For | ast.While):
            begin = loop.lineno if isinstance(loop, ast.While) else loop.body[0].lineno
            end = loop.end_lineno or begin
            for lines in seen.values():
                # A name from before the loop is needed again in the next round.
                if min(lines) < loop.lineno and any(
                    begin <= line <= end for line in lines
                ):
                    lines.append(end)
    return {name: (min(lines), max(lines)) for name, lines in seen.items()}


def in_mind(function: ast.FunctionDef) -> list[int]:
    """For every line of a function: how many names are alive?"""
    spans = lives(function).values()
    lines = range(function.lineno, (function.end_lineno or function.lineno) + 1)
    return [sum(first <= line <= last for first, last in spans) for line in lines]


def nameless_numbers(function: ast.FunctionDef) -> Iterator[ast.Constant]:
    for node in ast.walk(function):
        if (
            isinstance(node, ast.Constant)
            and type(node.value) is int
            and node.value not in WELL_KNOWN
        ):
            yield node


def measure(text: str) -> tuple[int, int, int, int, int, int]:
    tree = ast.parse(text)
    all_functions = functions(tree)
    code = [
        line
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    return (
        len(code),
        len(all_functions),
        max(length(function) for function in all_functions),
        max(depth(function) for function in all_functions),
        sum(1 for function in all_functions for _ in nameless_numbers(function)),
        max(max(in_mind(function)) for function in all_functions),
    )


if __name__ == "__main__":
    print("                lines  functions  longest  deepest  nameless  in mind")
    for name, path in VERSIONS.items():
        numbers = measure((HERE / path).read_text())
        print(f"{name:15}", "".join(f"{number:9}" for number in numbers))
