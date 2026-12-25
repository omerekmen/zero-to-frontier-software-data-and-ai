"""Two functions that differ only in a name, and still get other instructions."""

import dis
from typing import Any

PROGRAM = """
import types

def f():
    types = {}
    return types.values()
"""


def instructions(program: str) -> list[str]:
    space: dict[str, Any] = {}
    exec(program, space)  # noqa: S102 - our own text
    return [step.opname for step in dis.get_instructions(space["f"])]


def main() -> None:
    other = PROGRAM.replace("types = {}", "kinds = {}").replace("types.v", "kinds.v")
    for name, program in (("types", PROGRAM), ("kinds", other)):
        print(f"{name}: {' '.join(instructions(program))}")


if __name__ == "__main__":
    main()
