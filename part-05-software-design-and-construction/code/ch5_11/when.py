"""How long shall we think? A day costs a little, and a mistake costs a lot, once.

All costs are days of work. After a day of thinking, a part of the doubt is still there.
"""

from math import log

DOUBT = 0.4  # if we decide today, we are wrong in 4 of 10 cases
STAYS = 0.8  # after a day of thinking, 8 tenths of the doubt are still there
WAIT = 1.0  # and this is what the day costs


def cost(days: float, mistake: float) -> float:
    return WAIT * days + mistake * DOUBT * float(STAYS**days)


def best(mistake: float) -> float:
    """The day on which one more day of thinking costs as much as it saves."""
    learns = log(1 / STAYS)
    return max(0.0, log(mistake * DOUBT * learns / WAIT) / learns)


def main() -> None:
    print(
        "a mistake costs   think for   and be wrong in   total   today   after 30 days"
    )
    for mistake in (5, 50, 500, 5_000):
        days = best(mistake)
        wrong = DOUBT * STAYS**days
        total, today, month = (cost(day, mistake) for day in (days, 0, 30))
        print(f"{mistake:8,} days {days:8.1f} days{wrong:16.1%}", end="")
        print(f"{total:9.0f}{today:8,.0f}{month:12.0f}")
    more = log(10) / log(1 / STAYS)
    print(f"\nif the mistake is ten times as expensive, think {more:.1f} days longer")


if __name__ == "__main__":
    main()
