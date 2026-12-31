"""What lies on the shelf, and in which district? Before we remember the answer: why is it so expensive?

uv run --frozen town.py
"""

import re

from board import HERE, Line, ask, filled, quickly

SOURCE = HERE / "rides/crates/town/src/lib.rs"


def question() -> str:
    """The same words that our house uses. They stand in the crate `town`."""
    found = re.search(r'QUESTION: &str = "(.+?)";', SOURCE.read_text(), re.DOTALL)
    assert found is not None
    return found[1].replace("$1", "date '2026-12-31' - 90")


def look(line: Line, name: str) -> None:
    """How long does it take, and which way does PostgreSQL go?"""
    plan = ask(line, question())
    way = " and ".join(f"{node.kind.lower()} on {node.on}" for node in plan if node.on)
    print(f"{name:34}{quickly(line, question()):>6.1f} ms   {way}")


if __name__ == "__main__":
    with filled() as line:
        rows = line.execute(question().encode()).fetchone()
        assert rows is not None
        print(
            f"the page has {str(rows[0]).count('kind')} lines and {len(str(rows[0])):,} bytes\n"
        )
        look(line, "as it comes out of its box")
        line.execute("SET random_page_cost = 1.1")
        look(line, "one page costs what it really costs")
        line.execute("CREATE INDEX ON things (day)")
        line.execute("ANALYZE things")
        look(line, "and with a list by day")
