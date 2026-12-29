"""The things of the hotel, found in two ways. The first one knows the way, the second one does not."""

from own import Line, house
from year import HOTEL, fill

QUESTION = """
SELECT thing, what
FROM things JOIN rides USING (ride)
WHERE guest = 9
"""
type Things = list[tuple[object, ...]]


def walk(things: Things, guest_of: dict[object, object]) -> Things:
    """Along the whole shelf, one thing after the other."""
    mine: Things = []
    for thing, ride, what in things:
        if guest_of[ride] == HOTEL:
            mine.append((thing, what))
    return mine


def ask(line: Line) -> Things:
    """Here, nobody says a word about the way."""
    return line.execute(QUESTION.encode()).fetchall()


def main() -> None:
    """Both ways have to find the same."""
    with house() as server, server.line() as line:
        fill(line)
        things = line.execute(
            "SELECT thing, ride, what FROM things ORDER BY thing"
        ).fetchall()
        rides = line.execute("SELECT ride, guest FROM rides").fetchall()
        walked, asked = walk(things, dict(rides)), ask(line)  # type: ignore[arg-type]
        print(f"on the shelf: {len(things):,}, of the hotel: {len(walked)}")
        print("both ways find the same:", set(walked) == set(asked))


if __name__ == "__main__":
    main()
