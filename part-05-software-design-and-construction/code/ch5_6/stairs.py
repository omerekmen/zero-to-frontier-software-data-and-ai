"""What did the old program know that is not on the sheet of paper? One thing after the other."""

import csv
import datetime

import paper
from nights import HERE, Answer, Night, load

RULES = [
    ("nothing", "only what is on the sheet of paper"),
    ("vouchers", "vouchers are left out, because Marta pays them by hand"),
    ("cents", "every single fee is cut down to whole cents"),
    ("Rui", "driver 17 never pays a fee"),
    ("order", "10 comes before 2, as in a dictionary"),
    ("Saturday", "the Sunday bonus is for the rides of Saturday"),
    ("bonus", "the bonus is cut down to whole cents, too"),
]


def settle(
    rides: list[paper.Ride], today: datetime.date, known: set[str]
) -> dict[str, int]:
    """The program from the sheet of paper, and everything that we have learned since."""
    result = {}
    if "vouchers" in known:
        rides = [ride for ride in rides if ride[1] in ("card", "cash")]
    for driver in sorted({ride[0] for ride in rides}):
        own = [(paid, cents) for who, paid, cents in rides if who == driver]
        cash = sum(cents for paid, cents in own if paid == "cash")
        fees = [cents * 0.2 for _, cents in own]
        if "cents" in known:
            fees = [int(fee) for fee in fees]
        if "Rui" in known and driver == 17:
            fees = []
        money = sum(cents for _, cents in own) - sum(fees) - cash
        if len(own) >= 10:
            money += 500
        day = today if "Saturday" in known else today - datetime.timedelta(days=1)
        if day.weekday() == 6:
            money += int(money * 0.1) if "bonus" in known else money * 0.1
        result[str(driver)] = round(money)
    return dict(sorted(result.items())) if "order" in known else result


def answer(night: Night, known: set[str]) -> Answer:
    lines = [line.split(";") for line in night.rides.split()]
    rides = [(int(f[0]), f[1], int(f[2] or 0)) for f in lines if len(f) == 3]
    result = settle(rides, night.today, known)
    paid = {driver: money for driver, money in result.items() if money > 0}
    bank = [f"{driver};{money}\n" for driver, money in paid.items()]
    debts = [f"{driver};{-money}\n" for driver, money in result.items() if money < 0]
    return Answer("".join(bank) + f"SUM;{sum(paid.values())}\n", "".join(debts))


def main() -> None:
    known: set[str] = set()
    rows = []
    for name, text in RULES:
        known.add(name)
        right = [
            sum(
                answer(night, known) == was for night, was in load(HERE / f"{file}.txt")
            )
            for file in ("november", "invented")
        ]
        print(f"{right[0]:2} of 30, {right[1]:3} of 300  {text}")
        rows.append((name, *right))
    with open(HERE / "stairs.csv", "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerows([("rule", "november", "invented"), *rows])


if __name__ == "__main__":
    main()
