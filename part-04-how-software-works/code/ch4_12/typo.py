"""Ana types a street, and makes a mistake. Which street has she meant?"""

import random
import time
from collections.abc import Sequence

STREETS = """Rua Augusta, Rua do Ouro, Rua da Prata, Rua Garrett, Rua do Carmo, Rua do Alecrim,
Rua da Rosa, Rua do Século, Rua da Atalaia, Rua Áurea, Rua de São Bento, Rua da Bica,
Rua dos Douradores, Rua da Conceição, Rua do Norte, Rua Castilho, Rua Rosa Araújo,
Avenida da Liberdade, Avenida Almirante Reis, Praça do Comércio, Largo do Carmo, Rossio"""

type Table = list[list[int]]


def table(a: Sequence[str], b: Sequence[str]) -> Table:
    """In row i and column j: how many changes turn the first i letters of a into the
    first j letters of b? A change is one letter more, one less, or another one."""
    rows = [list(range(len(b) + 1))]
    for i, letter in enumerate(a, start=1):
        above, row = rows[-1], [i]
        for j, other in enumerate(b, start=1):
            row.append(
                min(
                    above[j] + 1,  # one letter less
                    row[j - 1] + 1,  # one letter more
                    above[j - 1] + (letter != other),  # the same letter, or another one
                )
            )
        rows.append(row)
    return rows


def changes(a: str, b: str) -> list[str]:
    """Walks through the finished table from the end to the beginning, and tells the story."""
    rows, i, j, story = table(a, b), len(a), len(b), []
    while i or j:
        here = rows[i][j]
        if i and j and here == rows[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            i, j = i - 1, j - 1
            if a[i] != b[j]:
                story.append(f"{a[i]} becomes {b[j]}")
        elif j and here == rows[i][j - 1] + 1:
            j -= 1
            story.append(f"put in {b[j]}")
        else:
            i -= 1
            story.append(f"take out {a[i]}")
    return story[::-1]


def distance(a: str, b: str) -> int:
    """Only the last number of the table. For this, one row at a time is enough."""
    row = list(range(len(b) + 1))
    for i, letter in enumerate(a, start=1):
        corner, row[0] = row[0], i
        for j, other in enumerate(b, start=1):
            new = min(row[j] + 1, row[j - 1] + 1, corner + (letter != other))
            corner, row[j] = row[j], new
    return row[-1]


def nearest(typed: str, streets: list[str], number: int = 3) -> list[tuple[int, str]]:
    typed = typed.casefold()
    return sorted((distance(typed, s.casefold()), s) for s in streets)[:number]


def many_streets(number: int, dice: random.Random) -> list[str]:
    """Names that nobody has ever given to a street."""
    parts = [first + then for first in "bcdlmnprstv" for then in "aeiou"]
    kinds = ("Rua", "Avenida", "Largo", "Travessa")
    return [
        f"{dice.choice(kinds)} {''.join(dice.choices(parts, k=4)).title()}"
        for _ in range(number)
    ]


if __name__ == "__main__":
    typed, meant = "agosta", "augusta"
    print("        " + "  ".join(meant))
    for letter, row in zip(" " + typed, table(typed, meant), strict=True):
        print(letter, *(f"{number:2}" for number in row))
    print(f"{typed} -> {meant}:", ", ".join(changes(typed, meant)))

    streets = STREETS.replace("\n", " ").split(", ")
    for typed in ("Rua Agosta", "Rua Garet", "Avenida de Librade", "Rua Aurea"):
        found = [f"{name} ({far})" for far, name in nearest(typed, streets)]
        print(f"{typed:20}{', '.join(found)}")

    streets = many_streets(10_000, random.Random(1))
    begin = time.perf_counter()
    nearest("Rua Agosta", streets)
    print(f"10,000 streets: {(time.perf_counter() - begin) * 1e3:.0f} ms")
