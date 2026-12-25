# night.py - runs every night at 3:00. DO NOT TOUCH! (T.)
import datetime
import os


def go(p):
    d = {}
    f = open(os.path.join(p, "rides.txt"))
    for l in f:
        x = l.strip().split(";")
        if len(x) == 3:
            if x[0] not in d:
                d[x[0]] = [0, 0, 0]
            if x[1] == "card":
                if x[0] == "17":
                    b = 0
                else:
                    b = int(int(x[2]) * 0.2)
                d[x[0]][0] = d[x[0]][0] + int(x[2]) - b
                d[x[0]][2] = d[x[0]][2] + 1
            elif x[1] == "cash":
                if x[0] == "17":
                    b = 0
                else:
                    b = int(int(x[2]) * 0.2)
                d[x[0]][1] = d[x[0]][1] + b
                d[x[0]][2] = d[x[0]][2] + 1
    f.close()
    t = 0
    s = ""
    for k in sorted(d):
        m = d[k][0] - d[k][1]
        if d[k][2] > 9:
            m = m + 500
        if datetime.date.today().weekday() == 6:  # more on Sundays
            m = m + int(m * 0.1)
        if m > 0:
            s = s + k + ";" + str(m) + "\n"
            t = t + m
        if m < 0:
            g = open(os.path.join(p, "debts.txt"), "a")
            g.write(k + ";" + str(-m) + "\n")
            g.close()
    s = s + "SUM;" + str(t) + "\n"
    f = open(os.path.join(p, "bank.txt"), "w")
    f.write(s)
    f.close()


if __name__ == "__main__":
    go("/var/rides/today")
