"""The programs and numbers behind some of the answers."""

import random

from crowd import evening
from guard import GUESTS, Rule, all_different, broken, total
from islands import RULES, islands
from seat import SEATS, Shelf, Steps, orders

# 8. A new rule: the open bills of a guest are never more than 50 euros together.
LIMIT = {"amount", "payments", "all bills of the guest"}

# 9. Do these rules need a guard?
MORE_RULES = [
    Rule(
        "no two guests have the same nickname",
        [
            ("Ana is called fox", 1),
            ("Carl is called fox", 1),
            ("Dana is called owl", 2),
        ],
        all_different,
    ),
    Rule(
        "a voucher is used only once",
        [("Ana uses the voucher", 1), ("Carl uses the voucher", 1)],
        lambda state: len(state) <= 1,
    ),
    Rule(
        "the number of trips never goes down", GUESTS, lambda state: total(state) >= 0
    ),
]


# 11. Everybody writes a row of their own, and no two rows may have the same seat.
def own_row(shelf: Shelf) -> Steps:
    """Looks for the next free seat, and asks the database for exactly this one."""
    while True:
        seat = shelf["guests"] + 1
        yield
        if seat > SEATS:
            return False
        if seat == shelf["guests"] + 1:  # the database: is this seat still free?
            shelf["guests"] = seat
            return True


def main() -> None:
    [island] = islands([*list(RULES.values())[2:4], LIMIT])
    print(f"8. one island: {', '.join(sorted(island))}")
    for rule in MORE_RULES:
        print(f"9. {'guard' if broken(rule) else 'free '} {rule.name}")
    load = 30 * 0.02 / 5
    print(
        f"10. load {load:.2f}: {1 / (1 - load):.2f} tries, and the end at {5 / 0.02:.0f}"
    )
    # The program knows 50 ms, so 12 requests per second are the same load as 30 with 20 ms
    print(f"10. with dice: {evening(5, 12, random.Random(10)):.2f} tries")
    ends = orders(own_row, 3)
    wrong = sum(number for (_, happy), number in ends.items() if happy > SEATS)
    print(f"11. {wrong} of {ends.total()} orders are wrong")


if __name__ == "__main__":
    main()
