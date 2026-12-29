"""How many pages does each way need, if we want more and more rows of the same table?

A million rides lie on the shelf in the order of their numbers. So `ride <= n` wants rows that lie
next to each other. `guest <= n` wants rows that lie everywhere.
"""

from asks import Node, ask, quickly
from own import Line, house
from year import GUESTS, RIDES, fill

SHARES = [0.001, 0.01, 0.03, 0.06, 0.1, 0.5, 1, 2, 5, 10, 20, 50, 100]  # of 100 rows
WAYS = {
    "Seq Scan": ["enable_indexscan", "enable_bitmapscan"],
    "Index Scan": ["enable_seqscan", "enable_bitmapscan"],
    "Bitmap Heap Scan": ["enable_seqscan", "enable_indexscan"],
}


def forced(line: Line, question: str, last: int, way: str) -> tuple[Node, float]:
    """Takes away all other ways, so that only this one is left."""
    for name in WAYS[way]:
        line.execute(f"SET {name} = off".encode())
    node, ms = (
        ask(line, question, last, cold=True),
        quickly(line, question, last, times=5),
    )
    line.execute("RESET ALL")
    assert way in {step.kind for step in node}, node
    return node, ms


def main() -> None:
    """Three ways for rows that lie everywhere, two for rows in order, and the free choice."""
    with house(jit="off") as server, server.line() as line:
        fill(line)
        line.execute("CREATE INDEX rides_guest ON rides (guest)")
        line.execute("VACUUM ANALYZE")
        for column, most in (("guest", GUESTS), ("ride", RIDES)):
            question = f"SELECT sum(length(district)) FROM rides WHERE {column} <= %s"
            count = f"SELECT count(*) FROM rides WHERE {column} <= %s"
            print(
                f"\nWHERE {column} <= n: pages, and milliseconds with all pages in memory"
            )
            print(
                f"{'rows':>9} {'walk':>13} {'list':>17} {'bitmap':>15}   PostgreSQL takes"
            )
            for share in SHARES:
                last = max(1, round(most * share / 100))
                if column == "guest" and last == 1 and share < 0.01:
                    continue
                row = line.execute(count.encode(), [last]).fetchone()
                assert row is not None
                shown = f"{row[0]:>9,}"
                for way in WAYS:
                    node, ms = forced(line, question, last, way)
                    shown += f" {node.pages:>8,} {ms:>6.1f}"
                print(shown, " ", ask(line, question, last).below[0].kind)


if __name__ == "__main__":
    main()
