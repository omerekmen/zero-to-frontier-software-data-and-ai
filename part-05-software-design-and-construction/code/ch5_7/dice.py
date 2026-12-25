"""Throws the dice for one Friday at Rides, and writes friday.csv. No real person is in it."""

import csv
import random
from pathlib import Path

HERE = Path(__file__).parent
COLUMNS = "number guest driver asked accepted got_in got_out cancelled cents payers"
# How many people ask for a ride in each hour, from 6 in the morning to 2 at night
HOURS = [1, 3, 5, 4, 3, 3, 4, 4, 3, 3, 4, 6, 7, 7, 6, 6, 8, 8, 6, 3]
GUESTS, DRIVERS = 900, 88


def clock(minutes: int) -> str:
    return f"{minutes // 60 % 24:02}:{minutes % 60:02}"


def friday(dice: random.Random) -> list[dict[str, object]]:
    """Every tap on the button is one row. What has not happened stays empty."""
    diligence = {driver: dice.uniform(0.3, 1.7) for driver in range(1, DRIVERS + 1)}
    busy = dict.fromkeys(diligence, 0)  # until which minute?
    times = sorted(
        60 * dice.choices(range(6, 26), HOURS)[0] + dice.randrange(60)
        for _ in range(dice.randrange(1150, 1250))
    )
    rows = []
    for number, asked in enumerate(times, 1):
        row: dict[str, object] = dict.fromkeys(COLUMNS.split(), "")
        row |= {
            "number": number,
            "guest": dice.randrange(GUESTS),
            "asked": clock(asked),
        }
        rows.append(row)
        fate = dice.random()
        if fate < 0.06:  # nobody has accepted
            continue
        if fate < 0.10:  # the guest finds a bicycle after all
            row["cancelled"] = clock(asked + dice.randrange(1, 3))
            continue
        accepted = asked + dice.randrange(1, 4)
        free = [driver for driver, until in busy.items() if until < asked]
        driver = dice.choices(free, [diligence[one] for one in free])[0]
        row |= {"driver": driver, "accepted": clock(accepted)}
        if fate < 0.15:  # in the first five minutes, it is free
            end = dice.randrange(accepted, asked + 6)
            row["cancelled"] = clock(end)
        elif fate < 0.19:  # later, it costs 4 euros
            end = asked + dice.randrange(6, 14)
            row |= {"cancelled": clock(end), "cents": 400, "payers": 1}
        else:
            got_in = accepted + dice.randrange(4, 12)
            km = dice.randrange(10, 140) / 10
            end = got_in + 3 + int(2 * km)
            row |= {"got_in": clock(got_in), "got_out": clock(end)}
            row["cents"] = 325 + round(95 * km)
            row["payers"] = dice.choice([2, 2, 3, 4]) if dice.random() < 0.07 else 1
        busy[driver] = end
    return rows


if __name__ == "__main__":
    with open(HERE / "friday.csv", "w", newline="") as out:
        writer = csv.DictWriter(out, COLUMNS.split(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(friday(random.Random(57)))
