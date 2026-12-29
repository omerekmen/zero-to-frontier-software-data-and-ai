"""How many rows will come? PostgreSQL has to guess it before it chooses a way. Three guesses go wrong."""

from asks import Node, ask, quickly
from own import Line, house
from year import HOTEL, NEW, fill

FIRST = """
SELECT ride, day FROM rides WHERE guest = %s ORDER BY ride LIMIT 1
"""
TOGETHER = """
CREATE STATISTICS live_here (mcv) ON guest, district FROM rides;
"""


def tell(line: Line, what: str, question: str, *values: object, step: int = 0) -> Node:
    """What it has expected, what has come, and what this has cost."""
    node = ask(line, question, *values, cold=True)
    guess, ms = list(node)[step], quickly(line, question, *values)
    print(f"{what:<34} {guess.expected:>9,.0f} {guess.found:>7,.0f}", end=" ")
    print(f"{node.pages:>6,} {ms:>7.2f}   {node.way()}")
    return node


def main() -> None:
    """Two facts that belong together, somebody who is not like all others, and the first one in a row."""
    with house(jit="off") as server, server.line() as line:
        fill(line)
        for statement in (
            "CREATE INDEX rides_guest ON rides (guest)",
            "CREATE INDEX rides_district ON rides (district)",
            "VACUUM ANALYZE",
        ):
            line.execute(statement.encode())
        print(f"{'':<34} {'expected':>9} {'found':>7} {'pages':>6} {'ms':>7}   way")

        harbour = "SELECT * FROM rides WHERE guest = %s AND district = %s"
        tell(line, "the hotel", "SELECT * FROM rides WHERE guest = %s", HOTEL)
        tell(line, "the harbour", "SELECT * FROM rides WHERE district = %s", "Harbour")
        tell(line, "both of them", harbour, HOTEL, "Harbour")
        line.execute(TOGETHER)
        line.execute("ANALYZE rides")
        tell(line, "    counted together", harbour, HOTEL, "Harbour")

        print()
        badge = "SELECT * FROM rides JOIN guests USING (guest) WHERE badge = %s"
        tell(line, "the badge of the hotel", badge, "hotel-harbour")
        tell(line, "the badge of Ana", badge, "ana-17")

        print()
        tell(line, "the first ride of Ana", FIRST, 1, step=1)
        tell(line, "the first ride of a new guest", FIRST, NEW, step=1)
        line.execute("CREATE INDEX rides_guest_ride ON rides (guest, ride)")
        line.execute("ANALYZE rides")
        tell(line, "    with a list in this order", FIRST, NEW, step=1)


if __name__ == "__main__":
    main()
