"""A guard for the arrows: it reads every import, and looks up whether it is allowed."""

import ast
import tomllib
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
type Files = dict[str, str]  # "doors/guests.py" and its text


@dataclass(frozen=True)
class Arrow:
    file: str
    line: int
    to: str  # "office.py", "model/billing.py", or a name such as "sqlite3"

    @property
    def is_ours(self) -> bool:
        return self.to.endswith(".py")


def read(folder: Path) -> Files:
    return {
        path.relative_to(folder).as_posix(): path.read_text()
        for path in sorted(folder.rglob("*.py"))
        if path.name != "__init__.py"
    }


def ring(file: str) -> str:
    """doors/guests.py stands in the ring doors, and office.py is a ring of its own."""
    return file.split("/")[0].removesuffix(".py")


def arrows(files: Files) -> Iterator[Arrow]:
    for file, text in files.items():
        folder = file.split("/")[:-1]
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                for name in node.names:
                    yield Arrow(file, node.lineno, name.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and not node.level:
                yield Arrow(file, node.lineno, str(node.module).split(".")[0])
            elif isinstance(node, ast.ImportFrom):  # from ..model import billing
                start = folder[: len(folder) - node.level + 1]
                place = "/".join([*start, *(node.module or "").split(".")]).strip("/")
                for name in node.names:
                    inside = f"{place}/{name.name}.py"
                    to = inside if inside in files else f"{place}.py"
                    yield Arrow(file, node.lineno, to)


def against(files: Files, rules: dict[str, Any]) -> list[str]:
    """Every arrow that is not allowed, in words."""
    found = []
    for arrow in arrows(files):
        here, there = ring(arrow.file), ring(arrow.to)
        if arrow.is_ours:
            allowed = here == there or there in rules["knows"][here]
        else:
            allowed = there in rules["library"].get(here, [there])
        if not allowed:
            found.append(
                f"{arrow.file}, line {arrow.line}: {here} must not know {there}"
            )
    return found


def who_notices(files: Files, changed: str) -> set[str]:
    """Everybody who knows this file, directly or through others, and the file itself."""
    known_by = defaultdict(set)
    for arrow in arrows(files):
        known_by[arrow.to].add(arrow.file)
    seen, todo = {changed}, [changed]
    while todo:
        for file in known_by[todo.pop()] - seen:
            seen.add(file)
            todo.append(file)
    return seen


OSCAR = {
    "model/billing.py": "import sqlite3\n",
    "office.py": "from .tools.card_bank import CardBank\n",
}


def main() -> None:
    files = read(HERE / "rides")
    rules = tomllib.loads((HERE / "rings.toml").read_text())
    print("ring    files  lines  may know")
    for name, knows in rules["knows"].items():
        mine = [text for file, text in files.items() if ring(file) == name]
        lines = sum(bool(line.strip()) for text in mine for line in text.splitlines())
        print(f"{name:7} {len(mine):5} {lines:6}  {', '.join(knows) or 'nobody'}")
    ours = {(arrow.file, arrow.to) for arrow in arrows(files) if arrow.is_ours}
    print(f"\n{len(ours)} arrows, {len(against(files, rules))} against the rules")

    print(f"\nif this file changes, so many of the {len(files)} files may notice it")
    for file in ("model/money.py", "needs.py", "office.py"):
        print(f"  {file:22} {len(who_notices(files, file)):3}")
    for file in ("doors/guests.py", "tools/sqlite_shelf.py", "main.py"):
        print(f"  {file:22} {len(who_notices(files, file)):3}")

    print("\nand with two shortcuts by Oscar")
    for file, shortcut in OSCAR.items():
        files[file] = shortcut + files[file]
    for remark in against(files, rules):
        print(f"  {remark}")


if __name__ == "__main__":
    main()
