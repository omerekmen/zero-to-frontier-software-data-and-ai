"""One card for every word, and a lamp. Horace Taylor did this with birds, and Nuno does it with lost things.

uv run --frozen cards.py
"""

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from functools import reduce
from operator import and_, or_

from notes import Card, card, same_words
from shelf import filled

HOTEL = """
SELECT thing, things.day, what FROM things JOIN rides USING (ride)
WHERE guest = 9 ORDER BY thing
"""


def punch(things: Sequence[Card]) -> dict[str, int]:
    """Makes a card for every word. A card is a number, and each 1 in it is a hole."""
    cards: dict[str, int] = defaultdict(int)
    for place, one in enumerate(things):
        for word in re.findall(r"\w+", one.note.lower()):
            cards[word] |= 1 << place
    return cards


def light(things: Sequence[Card], cards: Iterable[int]) -> list[Card]:
    """Lays a few cards on each other, and looks where the light still comes through."""
    through = reduce(and_, cards)
    return [one for place, one in enumerate(things) if through >> place & 1]


def draw(name: str, holes: int, places: range) -> str:
    """How such a card looks."""
    return f"{name:23}" + "".join(
        "○" if holes >> place & 1 else "·" for place in places
    )


if __name__ == "__main__":
    with filled() as line:
        rows = line.execute(HOTEL.encode()).fetchall()
    things = [card(*row) for row in rows]  # type: ignore[arg-type]
    cards = punch(things)
    places = range(len(things) - 50, len(things))
    print(
        f"{len(things)} things, and {len(cards)} cards. The last fifty places of a few of them:\n"
    )
    for word in ("cloth", "button", "dog", "purse", "wallet", "billfold"):
        print(draw(word, cards.get(word, 0), places))

    same = reduce(or_, (cards.get(word, 0) for word in same_words()["purse"]))
    print("\n" + draw("one of the last three", same, places))
    print(draw("and dog, and cloth", same & cards["dog"] & cards["cloth"], places))
    for one in light(things, [same, cards["dog"], cards["cloth"]]):
        print(f"\n{one.thing}, found on {one.day}: {one.note}")
