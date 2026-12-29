"""The programs behind some of the answers.

uv run --frozen exercises.py
"""

import math
from itertools import permutations

from cloakroom import command
from two_truths import Shelf, tell_both, tell_the_number

SQUARE = math.log(2) ** 2


def cards_by_hand() -> None:
    """Four things, and two cards."""
    yellow, wallet = 0b0101, 0b1001
    print(
        f"2. yellow {yellow:04b}, wallet {wallet:04b}, both {yellow & wallet:04b}, one of them {yellow | wallet:04b}"
    )


def letter() -> None:
    """How long is a question for Redis, and how long is its answer?"""
    question, answer = command(("GET", "code:471108")), b"$8\r\nguest 17\r\n"
    print(f"3. {question!r} has {len(question)} signs, and the answer {len(answer)}")


def rare() -> None:
    """Three notes: *yellow wallet*, *yellow hat* and *brown hat*. What is a word worth?"""
    worth = {n: math.log((3 - n + 0.5) / (n + 0.5)) for n in (1, 2)}
    print(f"5. on one of three notes {worth[1]:.2f}, on two of them {worth[2]:.2f}")


def filters() -> None:
    """Five runs, and not more than one useless block for a hundred questions."""
    print(f"6. {-math.log(0.01 / 5) / SQUARE:.1f} bits for each key, instead of 10")


def orders() -> None:
    """The four rows of the formal setup, in the order of the two keys that one can build from them."""
    rows = [(7, "08:00:00"), (9, "08:00:03"), (7, "08:00:10"), (7, "08:00:20")]
    left = [f"  {car}   {at}" for car, at in sorted(rows)]
    right = [f"  {at}   {car}" for at, car in sorted((at, car) for car, at in rows)]
    print("8. two keys for the same rows")
    print(
        f"{'first the car, then the moment':39}{'first the moment, then the car'}",
        *(f"{one:39}{other}" for one, other in zip(left, right)),
        sep="\n",
    )


def falls() -> None:
    """Nuno and Ben tell both shelves. Each of them may fall after his first step, or not."""
    for told, way in (("", tell_both), (" with numbers", tell_the_number)):
        ends = []
        for order in sorted(set(permutations(["Nuno", "Nuno", "Ben", "Ben"]))):
            for fallen in ((), ("Nuno",), ("Ben",), ("Nuno", "Ben")):
                truth, search = Shelf(), Shelf()
                both = {
                    "Nuno": way("box 4", truth, search),
                    "Ben": way("box 9", truth, search),
                }
                done = {"Nuno": 0, "Ben": 0}
                for name in order:
                    if done[name] == 0 or name not in fallen:
                        next(both[name])
                        done[name] += 1
                ends.append(truth.place == search.place)
        print(f"10. {ends.count(False)} of {len(ends)} ends are wrong{told}")


def plans() -> None:
    """How much is the best plan worth, if each run is so many times as long as the one before?"""
    for times in (2, 5, 10):
        keys = [times**n for n in range(5)]
        middle = sum(n * math.log(n / keys[-1]) for n in keys) / sum(keys)
        longest = math.exp(-10 * SQUARE - middle)
        best = sum(longest * n / keys[-1] for n in keys)
        same = 5 * math.exp(-10 * SQUARE)
        print(
            f"16. {times:>2} times as long: {same:.4f} and {best:.4f}, which is {same / best:.1f} times as good"
        )


if __name__ == "__main__":
    for exercise in (cards_by_hand, letter, rare, filters, orders, falls, plans):
        exercise()
