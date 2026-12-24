"""What does it cost to remember for a long time, and what for a short time?

A thousand resolvers send a million visits a day to one service. A few of them belong to
large companies and send many visits, and most of them send only a few.

Every resolver lives in the same circle: it asks, remembers the answer for ttl seconds, and
then waits for its next visitor, which takes 1 / rate seconds on average.
"""

import csv
from pathlib import Path

DAY = 86400
OUTAGE = 152 * 60  # so long were the name servers of one provider silent in 2026
SHARES = [1 / rank for rank in range(1, 1001)]
RATES = [1_000_000 / DAY * share / sum(SHARES) for share in SHARES]  # visits per second


def questions(ttl: float) -> float:
    """How many questions reach our name servers in one day."""
    return sum(DAY / (ttl + 1 / rate) for rate in RATES)


def remembered(ttl: float, later: float) -> float:
    """The share of visits that still find the old answer, so many seconds later."""
    left = max(0.0, ttl - later)
    return sum(rate * left / (ttl + 1 / rate) for rate in RATES) / sum(RATES)


def lost(ttl: float) -> float:
    """The share of visits without an address while all our name servers are silent."""
    moments = range(0, OUTAGE, 10)
    return 1 - sum(remembered(ttl, moment) for moment in moments) / len(moments)


if __name__ == "__main__":
    times = {"1 minute": 60, "5 minutes": 300, "1 hour": 3600, "1 day": DAY}
    print("remember   questions   at the old address after a move   lost in an outage")
    print(
        "for            a day       after 1 minute      1 hour         of 152 minutes"
    )
    for title, ttl in times.items():
        old = [remembered(ttl, later) for later in (60, 3600)]
        print(
            f"{title:10}{questions(ttl):10,.0f}{old[0]:20.0%}{old[1]:12.0%}{lost(ttl):23.0%}"
        )
    with Path("ttl.csv").open("w", newline="") as file:
        table = csv.writer(file, lineterminator="\n")
        table.writerow(["minutes_after", *times])
        for minutes in (0, 1, 2, 5, 10, 20, 30, 60, 120, 240, 480, 720, 1080, 1440):
            row = [f"{remembered(ttl, 60 * minutes):.4f}" for ttl in times.values()]
            table.writerow([minutes, *row])
