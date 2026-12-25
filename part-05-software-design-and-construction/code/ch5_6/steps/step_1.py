# night.py - runs every night at 3:00. DO NOT TOUCH! (T.)
import datetime
import os


def go(p):
    accounts = {}
    file = open(os.path.join(p, "rides.txt"))
    for line in file:
        ride = line.strip().split(";")
        if len(ride) == 3:
            if ride[0] not in accounts:
                accounts[ride[0]] = [0, 0, 0]
            if ride[1] == "card":
                if ride[0] == "17":
                    fee = 0
                else:
                    fee = int(int(ride[2]) * 0.2)
                accounts[ride[0]][0] = accounts[ride[0]][0] + int(ride[2]) - fee
                accounts[ride[0]][2] = accounts[ride[0]][2] + 1
            elif ride[1] == "cash":
                if ride[0] == "17":
                    fee = 0
                else:
                    fee = int(int(ride[2]) * 0.2)
                accounts[ride[0]][1] = accounts[ride[0]][1] + fee
                accounts[ride[0]][2] = accounts[ride[0]][2] + 1
    file.close()
    total = 0
    text = ""
    for driver in sorted(accounts):
        money = accounts[driver][0] - accounts[driver][1]
        if accounts[driver][2] > 9:
            money = money + 500
        if datetime.date.today().weekday() == 6:  # more on Sundays
            money = money + int(money * 0.1)
        if money > 0:
            text = text + driver + ";" + str(money) + "\n"
            total = total + money
        if money < 0:
            debts = open(os.path.join(p, "debts.txt"), "a")
            debts.write(driver + ";" + str(-money) + "\n")
            debts.close()
    text = text + "SUM;" + str(total) + "\n"
    file = open(os.path.join(p, "bank.txt"), "w")
    file.write(text)
    file.close()


if __name__ == "__main__":
    go("/var/rides/today")
