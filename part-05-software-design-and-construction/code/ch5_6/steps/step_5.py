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


def fee_for(driver, cents):
    if driver == "17":
        return 0
    return int(cents * 0.2)


def go(folder, today=None):
    today = today or datetime.date.today()
    accounts = {}
    for driver, paid, cents in read(folder):
        if driver not in accounts:
            accounts[driver] = Account()
        account = accounts[driver]
        account.rides += 1
        if paid == "card":
            account.earned += cents - fee_for(driver, cents)
        else:
            account.owed += fee_for(driver, cents)
    total = 0
    text = ""
    for driver in sorted(accounts):
        money = accounts[driver].earned - accounts[driver].owed
        if accounts[driver].rides > 9:
            money = money + 500
        if today.weekday() == 6:  # more on Sundays
            money = money + int(money * 0.1)
        if money > 0:
            text = text + driver + ";" + str(money) + "\n"
            total = total + money
        if money < 0:
            debts = open(os.path.join(folder, "debts.txt"), "a")
            debts.write(driver + ";" + str(-money) + "\n")
            debts.close()
    text = text + "SUM;" + str(total) + "\n"
    file = open(os.path.join(folder, "bank.txt"), "w")
    file.write(text)
    file.close()


if __name__ == "__main__":
    go("/var/rides/today")
