"""How many things must a reader keep in mind, line by line? Writes heads.csv for the picture."""

import ast
from pathlib import Path

from measure import functions, in_mind

HERE = Path(__file__).parent


def by_line(file: str) -> dict[int, int]:
    """Lines outside of all functions need no memory of their own."""
    tree = ast.parse((HERE / file).read_text())
    return {
        function.lineno + offset: things
        for function in functions(tree)
        for offset, things in enumerate(in_mind(function))
    }


if __name__ == "__main__":
    rows = ["program,line,things"]
    for file in ("old.py", "invoice.py"):
        things = by_line(file)
        rows += [f"{file},{line},{number}" for line, number in sorted(things.items())]
        over = sum(number > 4 for number in things.values())
        print(f"{file:12}{len(things):4} lines in functions")
        print(f"{'':12}{max(things.values()):4} things at most")
        print(f"{'':12}{over:4} lines with more than four")
    (HERE / "heads.csv").write_text("\n".join(rows) + "\n")
