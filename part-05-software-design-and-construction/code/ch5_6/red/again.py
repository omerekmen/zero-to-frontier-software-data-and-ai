"""Two attempts that look harmless. November is green, and both are wrong."""

import sys
from collections import Counter
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from nights import load, play


def result(name: str, file: str) -> Counter[str]:
    program = import_module(f"red.{name}")
    seen: Counter[str] = Counter()
    for night, answer in load(HERE.parent / f"{file}.txt"):
        try:
            seen["green" if play(program, night) == answer else "red"] += 1
        except ValueError as problem:
            seen[f"{type(problem).__name__}: {problem}"] += 1
    return seen


if __name__ == "__main__":
    for name in ("step_3", "tidy"):
        for file in ("november", "invented"):
            print(f"{name:7} {file:9}", dict(sorted(result(name, file).items())))
