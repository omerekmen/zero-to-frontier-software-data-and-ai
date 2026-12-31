"""How many questions find a note, how old is it, and how often is it wrong? By a formula, and by dice.

python3.15 old.py
"""

import random
from math import exp


def formula(x: float, changes: float) -> tuple[float, float, float]:
    """`x` questions and so many `changes` come by chance while one note is good.

    Hits, the middle age of an answer as a part of that time, and wrong answers. All of 1.
    """
    hits = x / (1 + x)
    wrong = 1 - (1 - exp(-changes)) / changes
    return hits, hits / 2, hits * wrong


def dice(
    x: float, changes: float, questions: int = 400_000
) -> tuple[float, float, float]:
    """The same with a clock and two dice. One note is good for a time of 1."""
    chance = random.Random(68)
    now, written, change = 0.0, -1.0, 0.0
    hits = wrong = 0
    ages = 0.0
    for _ in range(questions):
        now += chance.expovariate(x)
        if now - written >= 1:
            written = now
            change = now + chance.expovariate(changes)  # the next change after our note
        else:
            hits += 1
            ages += now - written
            wrong += change <= now
    return hits / questions, ages / questions, wrong / questions


def pages() -> None:
    """Four pages of Rides. How many questions come while a note is good?"""
    print("\na note for one minute")
    print(f"{'':36}{'questions in a minute':>22}{'of 100 find a note':>20}")
    for name, questions in {
        "the page of the whole town": 200 * 60,
        "the page of the hotel": 60 / 5,
        "a guest who waits for her umbrella": 2,
        "Ana, twice a day": 2 / (24 * 60),
    }.items():
        told = f"{questions:,.0f}" if questions >= 1 else f"{questions:.4f}"
        print(f"{name:36}{told:>22}{100 * formula(questions, 1)[0]:>20.2f}")


if __name__ == "__main__":
    print("while one note is good, so many ... come       of 100 answers")
    print(f"{'questions':>12}{'changes':>10}{'find a note':>26}{'are wrong':>18}")
    print(f"{'':22}{'formula':>16}{'dice':>10}{'formula':>10}{'dice':>8}")
    for x in (1, 12, 99):
        for changes in (0.01, 0.1, 1.0):
            left, right = formula(x, changes), dice(x, changes)
            assert abs(left[1] - right[1]) < 0.005
            print(
                f"{x:>12}{changes:>10}{100 * left[0]:>16.1f}{100 * right[0]:>10.1f}",
                end="",
            )
            print(f"{100 * left[2]:>10.2f}{100 * right[2]:>8.2f}")
    pages()
