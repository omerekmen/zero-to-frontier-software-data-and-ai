"""What the drivers have written about the lost things, and what the guests say on the phone.

Both of them mean the same thing. But they do not use the same words, and nobody checks the spelling.
Everything is invented. But it is always the same, because it comes from the same dice.

    uv run --frozen notes.py             ten notes, and ten guests
    uv run --frozen notes.py FOLDER      all of them, as files for the programs in Rust
"""

import random
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import chain
from pathlib import Path

from shelf import Line, filled

# What people say for the same thing. The first word is the one of our own list.
NAMES = {
    "wallet": ("wallet", "purse", "billfold"),
    "umbrella": ("umbrella", "brolly"),
    "phone": ("phone", "mobile", "smartphone"),
    "keys": ("keys", "keyring"),
    "hat": ("hat", "cap", "beanie"),
    "scarf": ("scarf", "shawl"),
    "glove": ("glove", "mitten"),
    "coat": ("coat", "jacket", "raincoat"),
    "book": ("book", "novel", "paperback"),
    "toy": ("toy", "teddy", "plushie"),
}
COLOURS = {
    "black": ("black", "dark"),
    "blue": ("blue", "navy"),
    "brown": ("brown", "tan"),
    "green": ("green", "olive"),
    "grey": ("grey", "gray", "silver"),
    "red": ("red", "crimson"),
    "white": ("white", "cream"),
    "yellow": ("yellow", "mustard"),
}
# What else one can say about it: how a driver writes it down, and how a guest says it.
MARKS: dict[str, dict[str, dict[str, tuple[str, str]]]] = {
    "wallet": {
        "made_of": {
            "leather": ("made of leather", "a leather one"),
            "cloth": ("made of cloth", "a cloth one"),
        },
        "closes_with": {
            "zip": ("with a zip", "it has a zipper"),
            "button": ("closes with a button", "it has two buttons"),
        },
        "inside": {
            "card": ("a library card inside", "my library card was in it"),
            "photo": ("photo of a dog inside", "there are photos of my dog in it"),
            "tickets": ("two tickets for the museum inside", "with a museum ticket"),
            "coins": ("only a few coins inside", "there was one coin in it"),
        },
    },
    "umbrella": {
        "handle": {
            "wood": ("handle of wood", "with a wooden handle"),
            "duck": ("the handle is a duck", "the one with the duck"),
            "metal": ("metal handle", "the handle is metal"),
        },
        "folds": {
            "yes": ("folding", "it folds"),
            "no": ("a long one", "a long one"),
        },
        "pattern": {
            "dots": ("with white dots", "it has dots on it"),
            "stripes": ("striped", "with stripes"),
        },
        "broken": {"rib": ("one rib is broken", "it has a broken rib")},
    },
    "phone": {
        "cover": {
            "cork": ("in a cork case", "the case is cork"),
            "rubber": ("rubber case", "with a rubber case"),
        },
        "screen": {"broken": ("cracked screen", "the screen has a crack")},
        "sticker": {
            "cat": ("sticker of a cat on the back", "with a cat sticker"),
            "star": ("sticker of a star on the back", "with a star sticker"),
        },
    },
    "keys": {
        "how_many": {
            "3": ("three of them", "there are three"),
            "5": ("five of them", "there are five"),
        },
        "on_the_ring": {
            "torch": ("small torch on the ring", "with a little torch"),
            "opener": ("bottle opener on the ring", "it opens bottles, too"),
            "bear": ("a tiny bear on the ring", "with a little bear"),
        },
    },
    "hat": {
        "made_of": {
            "wool": ("woollen", "it is wool"),
            "straw": ("made of straw", "a straw one"),
        },
        "sign": {
            "anchor": ("anchor on the front", "with an anchor"),
            "feather": ("a feather at the side", "there are feathers on it"),
        },
    },
    "scarf": {
        "made_of": {"silk": ("silk", "it is silk"), "wool": ("woollen", "it is wool")},
        "pattern": {
            "stripes": ("striped", "with stripes"),
            "flowers": ("with flowers", "one big flower on it"),
        },
        "ends": {"fringes": ("fringes at the ends", "it has a fringe")},
    },
    "glove": {
        "side": {
            "left": ("the left one", "the left one"),
            "right": ("the right one", "the right one"),
        },
        "made_of": {
            "leather": ("made of leather", "a leather one"),
            "wool": ("woollen", "it is wool"),
        },
        "lining": {"fur": ("fur inside", "with fur inside")},
    },
    "coat": {
        "hood": {"yes": ("with a hood", "it has a hood")},
        "button": {"missing": ("one button is missing", "a button was missing")},
        "pocket": {
            "map": ("map of the city in the pocket", "with city maps in the pocket"),
            "apple": ("an apple in the pocket", "there were two apples in it"),
        },
    },
    "book": {
        "about": {
            "birds": ("about birds", "it is about a bird"),
            "sailing": ("about sailing", "it is about sailors"),
            "chess": ("about chess", "about chess players"),
        },
        "marked": {
            "signed": ("signed on the first page", "with a signature"),
            "ribbon": ("a ribbon between the pages", "it has a ribbon"),
        },
    },
    "toy": {
        "animal": {
            "bear": ("a bear", "a little bear"),
            "rabbit": ("a rabbit", "it is a rabbit"),
            "elephant": ("an elephant", "a small elephant"),
        },
        "ear": {"torn": ("one ear is torn", "one of the ears is torn")},
        "sings": {"yes": ("it sings when one presses it", "it can sing")},
    },
}
PLACES = (
    *("on the back seat", "under the front seat", "in the boot", "next to the door"),
    *("between the seats", "on the floor"),
)
DRIVERS = ("Ben", "Eva", "Rui", "Selim", "Fatma")


@dataclass(frozen=True)
class Card:
    """Everything that we know about a found thing."""

    thing: int
    day: date
    kind: str
    colour: str
    marks: dict[str, str]
    place: str
    driver: str
    note: str


@dataclass(frozen=True)
class Call:
    """Somebody is on the phone. She knows roughly when it was."""

    thing: int  # hers. Nobody in the office knows this number yet
    first: int  # the first thing that we found in these days
    last: int
    words: str


def slip(text: str, dice: random.Random) -> str:
    """Somebody is in a hurry, and in one of the longer words, two letters change places or one is missing."""
    words = [found for found in re.finditer(r"[a-z]{5,}", text)]
    if not words:
        return text
    word = dice.choice(words)
    at = word.start() + dice.randrange(1, len(word[0]) - 1)
    if dice.random() < 0.5:
        return text[:at] + text[at + 1 :]
    return text[:at] + text[at + 1] + text[at] + text[at + 2 :]


def card(thing: int, day: date, what: str) -> Card:
    """What a driver writes about a thing that he has found."""
    dice = random.Random(f"card {thing}")
    colour, kind = what.split()
    choices = MARKS[kind]
    marks = {
        name: dice.choice([*values])
        for name, values in choices.items()
        if dice.random() < 0.6
    }
    told = [
        choices[name][value][0] for name, value in marks.items() if dice.random() < 0.9
    ]
    place, driver = dice.choice(PLACES), dice.choice(DRIVERS)
    first = f"{dice.choice(COLOURS[colour])} {dice.choice(NAMES[kind])}"
    note = ", ".join([first, *told])
    if dice.random() < 0.08:
        note = slip(note, dice)
    note = f"{note[0].upper()}{note[1:]}. Lay {place}."
    return Card(thing, day, kind, colour, marks, place, driver, note)


def call(lost: Card, first: int, last: int) -> Call:
    """What the guest says who has lost it. She knows it well, but she has other words for it."""
    dice = random.Random(f"call {lost.thing}")
    colour, kind = dice.choice(COLOURS[lost.colour]), dice.choice(NAMES[lost.kind])
    marks = [MARKS[lost.kind][name][value][1] for name, value in lost.marks.items()]
    words = ", ".join([f"my {colour} {kind}", *dice.sample(marks, min(2, len(marks)))])
    if dice.random() < 0.15:
        words = slip(words, dice)
    return Call(lost.thing, first, last, words)


def cards(line: Line) -> list[Card]:
    """All notes of the year, in the order in which the things were found."""
    rows = line.execute("SELECT thing, day, what FROM things ORDER BY thing")
    return [card(*row) for row in rows]  # type: ignore[arg-type]


def calls(cards: Sequence[Card], many: int = 300) -> list[Call]:
    """So many guests. Each of them has lost one of these things, and knows its day up to five days."""
    found = {}
    days = timedelta(days=5)
    for lost in random.Random(many).sample([one for one in cards if one.marks], many):
        near = [one.thing for one in cards if abs(one.day - lost.day) <= days]
        found[lost.thing] = call(lost, near[0], near[-1])
    return list(found.values())


def same_words() -> dict[str, tuple[str, ...]]:
    """Every word that has other words beside it, and all of them."""
    groups = [*NAMES.values(), *COLOURS.values()]
    return {word: group for group in groups for word in group}


def write(folder: Path, cards: Sequence[Card]) -> None:
    """The same as text, one line for each of them, with tabs between the parts."""
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        "notes": ((card.thing, card.note) for card in cards),
        "calls": ((one.thing, one.first, one.last, one.words) for one in calls(cards)),
        "same": chain(NAMES.values(), COLOURS.values()),
    }
    for name, rows in files.items():
        lines = ("\t".join(map(str, row)) + "\n" for row in rows)
        (folder / f"{name}.txt").write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    with filled() as line:
        everything = cards(line)
    if len(sys.argv) > 1:
        write(Path(sys.argv[1]), everything)
    else:
        for one in everything[:10]:
            print(f"{one.thing:>6}  {one.day}  {one.driver}: {one.note}")
        print()
        for guest in calls(everything)[:10]:
            print(f"{guest.thing:>6}  “{guest.words}”")
