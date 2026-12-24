"""The programs and numbers behind the answers."""

import ast
from collections.abc import Iterator
from datetime import date
from difflib import ndiff

from invoice import (
    BASE_PRICE,
    CANCELLATION_FEE,
    FREE_SECONDS,
    PRICE_PER_KM,
    Ride,
    is_night,
)
from measure import functions, in_mind
from old import calc


def is_free(seconds: int, *, cancelled: bool) -> bool:
    """Exercise 4: whoever calls this must write the name of the second argument."""
    return cancelled and seconds <= FREE_SECONDS


def voucher_in_a_tangle(ride: Ride) -> int:
    """Exercise 7: who gets half of the fee back?"""
    if ride.cancelled:
        if ride.seconds > FREE_SECONDS:
            if not is_night(ride.ordered_at):
                return CANCELLATION_FEE // 2
            else:
                return 0
        else:
            return 0
    else:
        return 0


def voucher(ride: Ride) -> int:
    if not ride.cancelled or ride.seconds <= FREE_SECONDS:
        return 0
    if is_night(ride.ordered_at):
        return 0
    return CANCELLATION_FEE // 2


def cancellation_fee(ordered_on: date) -> int:
    """Exercise 8: what counts is the day of the ride, and not the day of the invoice."""
    return 300 if ordered_on < date(2027, 1, 1) else 400


LONGEST = """\
def longest(rides):
    best = rides[0]
    for ride in rides:
        if ride.km > best.km:
            best = ride
    return best
"""


def compared_with_true(tree: ast.Module) -> Iterator[tuple[int, str]]:
    """Exercise 11: a new rule for the linter."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for side in [node.left, *node.comparators]:
                if isinstance(side, ast.Constant) and isinstance(side.value, bool):
                    yield node.lineno, f"leave out the {side.value}"


def changed_lines(before: str, after: str) -> str:
    marks = [line[0] for line in ndiff(before.splitlines(), after.splitlines())]
    return f"{marks.count('-')} gone, {marks.count('+')} new"


ONE_LINE = ('drivers = ["Ana", "Ben"]', 'drivers = ["Ana", "Ben", "Rui"]')
NO_COMMA = (
    'drivers = [\n    "Ana",\n    "Ben"\n]',
    'drivers = [\n    "Ana",\n    "Ben",\n    "Rui"\n]',
)
COMMA = (
    'drivers = [\n    "Ana",\n    "Ben",\n]',
    'drivers = [\n    "Ana",\n    "Ben",\n    "Rui",\n]',
)

if __name__ == "__main__":
    print("8.  a ride of December 31:", cancellation_fee(date(2026, 12, 31)))
    print("    a ride of January 1:  ", cancellation_fee(date(2027, 1, 1)))
    print("9.  a ride of -1 kilometres costs", BASE_PRICE + PRICE_PER_KM * -1, "cents")
    print(
        "10. things to remember, line by line:",
        *in_mind(functions(ast.parse(LONGEST))[0]),
    )
    print(
        "11.",
        *compared_with_true(ast.parse("if ride.cancelled == True:\n    stop()\n")),
    )
    print("12. all in one line:             ", changed_lines(*ONE_LINE))
    print("    one line each, without comma:", changed_lines(*NO_COMMA))
    print("    one line each, with comma:   ", changed_lines(*COMMA))
    header = "ordered_at,kind,km,end,seconds"
    ride = "2026-11-20 12:00,city,7.0,done,"
    print("14. Python:", calc([header, ride]).split())
