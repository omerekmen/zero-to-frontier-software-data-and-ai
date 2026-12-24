"""A small linter: a program that reads programs, and says where it would look twice."""

import ast
import sys
import tokenize
from collections.abc import Iterator
from io import StringIO
from itertools import pairwise
from pathlib import Path

from measure import depth, functions, length, lives, nameless_numbers

type Finding = tuple[int, str]

LONGEST = 40
DEEPEST = 3
SHORT_LIFE = 5


def short_names(tree: ast.Module) -> Iterator[Finding]:
    """An i in a loop of two lines is fine. But who remembers it after a whole page?"""
    for function in functions(tree):
        for name, (first, last) in lives(function).items():
            if len(name) <= 2 and last - first > SHORT_LIFE:
                yield (
                    first,
                    f"the name {name} must be remembered for {last - first} lines",
                )


def numbers(tree: ast.Module) -> Iterator[Finding]:
    for function in functions(tree):
        for node in nameless_numbers(function):
            yield node.lineno, f"what does {ast.unparse(node)} mean?"


def size(tree: ast.Module) -> Iterator[Finding]:
    for function in functions(tree):
        if length(function) > LONGEST:
            yield function.lineno, f"{function.name} has {length(function)} lines"
        if depth(function) > DEEPEST:
            yield (
                function.lineno,
                f"{function.name} has {depth(function)} blocks in each other",
            )


def silence(tree: ast.Module) -> Iterator[Finding]:
    """An error that nobody hears."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and isinstance(node.body[0], ast.Pass):
            yield node.lineno, "here an error disappears without a word"


def never_reached(tree: ast.Module) -> Iterator[Finding]:
    """What stands behind a return in the same block never runs."""
    leaving = (ast.Return, ast.Raise, ast.Continue, ast.Break)
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list):
            for before, after in pairwise(body):
                if isinstance(before, leaving):
                    yield after.lineno, "no way leads to this line"


def never_used(tree: ast.Module) -> Iterator[Finding]:
    for function in functions(tree):
        used = {node.id for node in ast.walk(function) if isinstance(node, ast.Name)}
        for argument in function.args.args:
            if argument.arg not in used and argument.arg not in ("self", "cls"):
                yield argument.lineno, f"nobody uses {argument.arg}"


def old_code(text: str) -> Iterator[Finding]:
    """The tree has no comments, so this rule must look at the words of the program."""
    for token in tokenize.generate_tokens(StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            try:
                body = ast.parse(token.string.lstrip("# ")).body
            except SyntaxError:
                continue  # good: this comment is written for people
            if body and isinstance(body[0], ast.Assign | ast.AugAssign):
                yield token.start[0], "this comment is old code"


RULES = [short_names, numbers, size, silence, never_reached, never_used]


def lint(text: str) -> list[Finding]:
    tree = ast.parse(text)
    findings = [finding for rule in RULES for finding in rule(tree)]
    return sorted([*findings, *old_code(text)])


if __name__ == "__main__":
    for path in sys.argv[1:]:
        findings = lint(Path(path).read_text())
        for line, message in findings:
            print(f"{path}:{line}: {message}")
        print(f"{path}: {len(findings)} remarks")
