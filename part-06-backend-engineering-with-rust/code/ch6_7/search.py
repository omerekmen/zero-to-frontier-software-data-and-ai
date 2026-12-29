"""300 guests are on the phone, and PostgreSQL searches for them.

uv run --frozen search.py
"""

import re
from collections.abc import Callable, Sequence
from time import perf_counter

from notes import MARKS, Call, Card, calls, cards, same_words
from shelf import Line, filled

TABLE = """
CREATE EXTENSION pg_trgm;
CREATE TABLE notes (
    thing integer PRIMARY KEY REFERENCES things,
    note  text NOT NULL,
    words tsvector GENERATED ALWAYS AS (to_tsvector('english', note)) STORED
);
"""
LISTS = """
CREATE INDEX notes_words ON notes USING gin (words);
CREATE INDEX notes_three ON notes USING gin (note gin_trgm_ops);
"""
# Between which numbers? The things have got them in the order of the days.
THESE_DAYS = "thing BETWEEN %s AND %s"
LIKE = f"SELECT thing FROM notes WHERE {THESE_DAYS} AND note ILIKE ALL (%s) ORDER BY thing LIMIT 10"
EVERY_WORD = f"""
SELECT thing FROM notes, websearch_to_tsquery('english', %s) AS question
WHERE {THESE_DAYS} AND words @@ question
ORDER BY ts_rank(words, question, 1) DESC, thing LIMIT 10
"""
ANY_WORD = EVERY_WORD.replace(
    "websearch_to_tsquery('english', %s) AS question",
    "(SELECT replace(plainto_tsquery('english', %s)::text, '&', '|')::tsquery AS question) AS said",
)
SAME = same_words()
OURS = "my yellow purse, a cloth one, there are photos of my dog in it"


def fill(line: Line, things: Sequence[Card]) -> None:
    """All notes, and two lists: one of the words, and one of every three signs that stand together."""
    line.execute(TABLE.encode())
    with line.cursor().copy("COPY notes (thing, note) FROM STDIN") as copy:
        for one in things:
            copy.write_row((one.thing, one.note))
    line.execute(LISTS.encode())
    line.execute("VACUUM ANALYZE notes")


def with_others(words: str) -> str:
    """Puts all words beside each other that mean the same."""
    return " ".join(
        " ".join(SAME.get(word, (word,))) for word in re.findall(r"\w+", words)
    )


def understands(things: Sequence[Card], guest: Call) -> list[int]:
    """Somebody who has read all notes of these days, and knows what every word means. Nobody can do more."""
    lost = things[guest.thing - 1]
    marks = MARKS[lost.kind]
    said = [
        marks[name][value][
            0
        ]  # the driver has other words for this, but it is the same mark
        for name, value in lost.marks.items()
        if marks[name][value][1] in guest.words
    ]

    def points(one: Card) -> int:
        right = 4 * (one.kind == lost.kind) + 2 * (one.colour == lost.colour)
        return right + sum(mark in one.note for mark in said if one.kind == lost.kind)

    near = things[guest.first - 1 : guest.last]
    return [
        one.thing
        for one in sorted(near, key=lambda one: (-points(one), one.thing))[:10]
    ]


def ways(line: Line, things: Sequence[Card]) -> dict[str, Callable[[Call], list[int]]]:
    """What one can do with the words of a guest."""

    def ask(told: str, *values: object) -> list[int]:
        return [int(str(row[0])) for row in line.execute(told.encode(), values)]

    def like(guest: Call, words: Sequence[str]) -> list[int]:
        return ask(LIKE, guest.first, guest.last, [f"%{word}%" for word in words])

    def days(guest: Call) -> tuple[int, int]:
        return guest.first, guest.last

    return {
        "LIKE, the whole sentence": lambda guest: like(guest, [guest.words]),
        "LIKE, colour and name": lambda guest: like(
            guest, guest.words.split(",")[0].split()[1:]
        ),
        "text search, every word": lambda guest: ask(
            EVERY_WORD, guest.words.replace(",", ""), *days(guest)
        ),
        "text search, any word": lambda guest: ask(ANY_WORD, guest.words, *days(guest)),
        "and other words for the same": lambda guest: ask(
            ANY_WORD, with_others(guest.words), *days(guest)
        ),
        "somebody who understands everything": lambda guest: understands(things, guest),
    }


def in_october(line: Line, things: Sequence[Card]) -> None:
    """The guest of yesterday. About the day, she only knows that it was in October."""
    october = [one.thing for one in things if one.day.month == 10]
    guest = Call(0, october[0], october[-1], OURS)
    print(f"\n“{OURS}”, among {len(october)} things")
    for thing in ways(line, things)["and other words for the same"](guest)[:3]:
        print(f"{thing}, {things[thing - 1].day}: {things[thing - 1].note}")


if __name__ == "__main__":
    with filled() as line:
        things = cards(line)
        guests = calls(things)
        fill(line, things)
        for name in ("notes", "notes_words", "notes_three"):
            row = line.execute("SELECT pg_table_size(%s)", (name,)).fetchone()
            print(f"{name:14}{int(str(row[0])) / 1e6 if row else 0:>6.1f} MB")
        print(f"\n{'':40}{'found':>12}{'milliseconds':>16}")
        for name, search in ways(line, things).items():
            begin = perf_counter()
            found = sum(guest.thing in search(guest) for guest in guests)
            each = (perf_counter() - begin) / len(guests) * 1e3
            print(f"{name:40}{found:>5} of {len(guests)}{each:>16.1f}")
        in_october(line, things)
