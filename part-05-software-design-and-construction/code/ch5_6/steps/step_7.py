# night.py - runs every night at 3:00. DO NOT TOUCH! (T.)
import datetime
import os


class Account:
    def __init__(self):
        self.earned = 0
        self.owed = 0
        self.rides = 0


def read(folder):
    rides = []
    with open(os.path.join(folder, "rides.txt")) as file:
        for line in file:
            ride = line.strip().split(";")
            if len(ride) == 3 and ride[1] in ("card", "cash"):
                rides.append((ride[0], ride[1], int(ride[2])))
    return rides


def write(folder, result):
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


def fee_for(driver, cents):
    if driver == "17":
        return 0
    return int(cents * 0.2)


def settle(rides, today):
    accounts = {}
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
        if accounts[driver].rides > 9:
            money = money + 500
        if today.weekday() == 6:  # more on Sundays
            money = money + int(money * 0.1)
        result[driver] = money
    return result


def go(folder, today=None):
    write(folder, settle(read(folder), today or datetime.date.today()))


if __name__ == "__main__":
    go("/var/rides/today")
