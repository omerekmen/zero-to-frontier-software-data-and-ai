"""The same letter, five houses. What has each of them understood?

python readers.py [exact]      out of the box, or with everything that we have switched on
"""

import sys
from collections.abc import Iterator

from houses import STACKS, House, opened

LETTERS = [
    '{"ring": "Costa"}',
    '{"ring": "Costa", "floor": null}',
    '{"ring": "Costa", "floor": 0}',
    '{"ring": "Costa", "floor": 3.0}',
    '{"ring": "Costa", "floor": 3.7}',
    '{"ring": "Costa", "floor": "3"}',
    '{"ring": "Costa", "floor": ""}',
    '{"ring": "Costa", "floor": true}',
    '{"ring": "Costa", "floor": 1, "floor": 2}',
    '{"ring": "Costa", "flor": 3}',
    '{"ring": "Costa", "Floor": 3}',
    '{"ring": 7}',
    '{"ring": null}',
    '{"ring": "Costa",}',
]


def understood(house: House, letter: str) -> str:
    """The house says in its answer where the courier will ring."""
    answer = house.ask("PUT /v1/things/5/delivery", letter.encode())
    if answer.status >= 400:
        return "no"
    here = answer.json()
    floor = "-" if here["floor"] is None else str(here["floor"])
    return floor if here["ring"] == "Costa" else f"{here['ring']!r}, {floor}"


def table(exact: bool) -> Iterator[list[str]]:
    """One row for every letter."""
    names = ["rust", "utoipa", *STACKS]
    yield ["", *names]
    columns = []
    for name in names:
        with opened(name, bank=5, **({} if exact else {"LAX": "1"})) as house:
            columns.append([understood(house, letter) for letter in LETTERS])
    for letter, *row in zip(LETTERS, *columns, strict=True):
        yield [letter, *row]


def main() -> None:
    for first, *others in table("exact" in sys.argv):
        print(f"{first:43}", *(f"{word:>10}" for word in others))


if __name__ == "__main__":
    main()
