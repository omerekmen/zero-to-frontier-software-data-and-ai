"""Settles with the drivers for one day. Runs every night at 3:00, after midnight."""

import datetime
import os

type Ride = tuple[str, str, int]  # the driver, card or cash, and the price in cents

RUI = "17"  # He lent us his car in the first week. Maya: he never pays a fee.
FEE = 0.20
ELECTRIC, ELECTRIC_FEE = {"4", "11", "20"}, 0.15  # from January 1, 2027 on
BUSY_DAY, EXTRA = 10, 500
SUNDAY = 6  # After midnight it is Sunday, so these are the rides of Saturday.
SATURDAY_BONUS = 0.10


class Account:
    def __init__(self) -> None:
        self.earned = 0
        self.owed = 0
        self.rides = 0


def read(folder: str) -> list[Ride]:
    """Only cards and cash. Marta pays the vouchers by hand."""
    rides = []
    with open(os.path.join(folder, "rides.txt")) as file:
        for line in file:
            ride = line.strip().split(";")
            if len(ride) == 3 and ride[1] in ("card", "cash"):
                rides.append((ride[0], ride[1], int(ride[2])))
    return rides


def write(folder: str, result: dict[str, int]) -> None:
    text = ""
    for driver, money in result.items():
        if money > 0:
            text += f"{driver};{money}\n"
        if money < 0:
            with open(os.path.join(folder, "debts.txt"), "a") as debts:
                debts.write(f"{driver};{-money}\n")
    total = sum(money for money in result.values() if money > 0)
    with open(os.path.join(folder, "bank.txt"), "w") as bank:
        bank.write(text + f"SUM;{total}\n")


def fee_for(driver: str, cents: int) -> int:
    if driver == RUI:
        return 0
    return int(cents * (ELECTRIC_FEE if driver in ELECTRIC else FEE))


def settle(rides: list[Ride], today: datetime.date) -> dict[str, int]:
    """What every driver gets. A number below zero is what he owes us."""
    accounts: dict[str, Account] = {}
    for driver, paid, cents in rides:
        if driver not in accounts:
            accounts[driver] = Account()
        account = accounts[driver]
        account.rides += 1
        if paid == "card":
            account.earned += cents - fee_for(driver, cents)
        else:
            account.owed += fee_for(driver, cents)
    result = {}
    for driver in sorted(accounts):
        money = accounts[driver].earned - accounts[driver].owed
        if accounts[driver].rides >= BUSY_DAY:
            money += EXTRA
        if today.weekday() == SUNDAY:
            money += int(money * SATURDAY_BONUS)
        result[driver] = money
    return result


def go(folder: str, today: datetime.date | None = None) -> None:
    write(folder, settle(read(folder), today or datetime.date.today()))


if __name__ == "__main__":
    go("/var/rides/today")
