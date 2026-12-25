"""The same program once more, written from the sheet of paper in the office.

You keep 80 percent of every ride. If the guest has paid in cash, you owe us our 20 percent.
Whoever has ten rides on a day gets 5 euros extra. On Sundays, there is 10 percent more.
"""

import datetime
from collections.abc import Iterable
from pathlib import Path

type Ride = tuple[int, str, int]


def read(folder: str) -> list[Ride]:
    lines = [line.split(";") for line in Path(folder, "rides.txt").read_text().split()]
    return [(int(f[0]), f[1], int(f[2] or 0)) for f in lines if len(f) == 3]


def settle(rides: Iterable[Ride], today: datetime.date) -> dict[int, int]:
    yesterday = today - datetime.timedelta(days=1)  # we run after midnight
    result = {}
    for driver in sorted({driver for driver, _, _ in rides}):
        own = [(paid, cents) for who, paid, cents in rides if who == driver]
        cash = sum(cents for paid, cents in own if paid == "cash")
        money = 0.8 * sum(cents for _, cents in own) - cash
        if len(own) >= 10:
            money += 500
        if yesterday.weekday() == 6:
            money *= 1.1
        result[driver] = round(money)
    return result


def go(folder: str, today: datetime.date | None = None) -> None:
    result = settle(read(folder), today or datetime.date.today())
    paid = {driver: money for driver, money in result.items() if money > 0}
    lines = [f"{driver};{money}" for driver, money in paid.items()]
    Path(folder, "bank.txt").write_text(
        "\n".join([*lines, f"SUM;{sum(paid.values())}\n"])
    )
    debts = [f"{driver};{-money}\n" for driver, money in result.items() if money < 0]
    if debts:
        Path(folder, "debts.txt").write_text("".join(debts))
