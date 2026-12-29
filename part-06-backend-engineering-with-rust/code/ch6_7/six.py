"""The same six questions for one PostgreSQL: once as it is, and once with the list that belongs to them.

uv run --frozen six.py
"""

import clock
import folders
import rings
import search
import trails
from notes import cards
from shelf import Line, ask, filled, quickly

CODES = """
CREATE TABLE codes (code text NOT NULL, guest integer NOT NULL);
INSERT INTO codes SELECT to_char(n, 'FM000000'), n FROM generate_series(1, 100000) AS n;
"""
RING = rings.STEPS % (rings.FIRST, 4, f"ARRAY['{rings.HOTEL}']")
CAR = "SELECT * FROM turns WHERE car = 7 AND at BETWEEN 5000 AND 5590"
# What do you know when you come? The question as it is, the right list, and the question for this list.
QUESTIONS = {
    "a number": (
        "SELECT guest FROM codes WHERE code = '017017'",
        "ALTER TABLE codes ADD PRIMARY KEY (code)",
        "SELECT guest FROM codes WHERE code = '017017'",
    ),
    "one thing, and you want everything": (
        folders.ONE["rows"],
        "ANALYZE folders",  # nothing is missing here: the folder is the list
        folders.ONE["folders"],
    ),
    "whose, and from when till when": (
        CAR,
        "CREATE INDEX ON turns (car, at) INCLUDE (speed, east, north)",
        CAR,
    ),
    "a few words": (
        "SELECT thing FROM notes WHERE note ~* 'purse|wallet|billfold' AND note ~* 'dog'",
        "CREATE INDEX ON notes USING gin (words)",
        "SELECT thing FROM notes WHERE words @@ to_tsquery('(purse | wallet | billfold) & dog')",
    ),
    "the clock": (
        clock.ONE_HOUR,
        "CREATE INDEX ON warmth USING brin (at)",
        clock.ONE_HOUR,
    ),
    "a neighbour": (RING, "CREATE INDEX ON uses (what, guest)", RING),
}


def fill(line: Line) -> None:
    """Everything that this chapter needs, but only with the keys."""
    things = cards(line)
    folders.fill(line, things)
    search.fill(line, things)
    rings.shelf(line, rings.uses())
    line.execute("DROP INDEX notes_words, notes_three, uses_what, marks_name")
    line.execute(trails.TABLE.format(name="turns").encode())
    spoken = trails.SPOKEN.format(name="turns", car="n % 1000", first=0, last=999_999)
    for told in (spoken, clock.POINTS, CODES, "VACUUM ANALYZE"):
        line.execute(told.encode())


if __name__ == "__main__":
    with filled(max_wal_size="8GB", shared_buffers="1GB") as line:
        fill(line)
        print(f"{'':36}{'as it is':>19}{'with the right list':>24}")
        print(f"{'':36}{'ms':>10}{'pages':>9}{'ms':>14}{'pages':>10}")
        for name, (plain, right_list, question) in QUESTIONS.items():
            before = quickly(line, plain, times=5), ask(line, plain).looks
            line.execute(right_list.encode())
            line.execute("VACUUM ANALYZE")
            after = quickly(line, question, times=21), ask(line, question).looks
            print(
                f"{name:36}{before[0]:>10.3f}{before[1]:>9,}{after[0]:>14.3f}{after[1]:>10,}"
            )
