"""Reads the tests aloud: every name is a sentence for somebody who has never programmed."""

import ast
from pathlib import Path

HERE = Path(__file__).parent


def sentences(file: Path) -> list[str]:
    tests = [
        node.name.removeprefix("test_").replace("_", " ")
        for node in ast.parse(file.read_text()).body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]
    return [test[0].upper() + test[1:] + "." for test in tests]


if __name__ == "__main__":
    print(*sentences(HERE / "test_rides.py"), sep="\n")
