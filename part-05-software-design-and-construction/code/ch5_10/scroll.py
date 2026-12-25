"""Ana scrolls through her rides. While she reads, the list moves."""

import random
import sqlite3
import sys
from collections import Counter
from collections.abc import Callable
from time import perf_counter

SIZE = 20

type Page = Callable[[list[int], int, list[int]], list[int]]


def skip(rides: list[int], size: int, seen: list[int]) -> list[int]:
    """Skip everything that she has already got, and take the next ones."""
    return rides[len(seen) : len(seen) + size]


def after(rides: list[int], size: int, seen: list[int]) -> list[int]:
    """Take the next ones that are older than the last one she has got."""
    older = [ride for ride in rides if not seen or ride < seen[-1]]
    return older[:size]


PLANS: dict[str, Page] = {"skip": skip, "after": after}


def by_hand() -> None:
    rides = [9, 8, 7, 6, 5, 4, 3, 2, 1]
    first = rides[:3]
    for what, now in {
        "a new ride comes, number 10": [10, *rides],
        "ride 9 disappears": rides[1:],
    }.items():
        print(f"the first page: {first}\n{what}")
        print(f"  skip three    {skip(now, 3, first)}")
        print(f"  after ride 7  {after(now, 3, first)}\n")


def scroll(plan: Page, dice: random.Random) -> tuple[int, int]:
    """One guest reads 1,000 rides. How many does she see twice, and how many never?"""
    rides = list(range(1_000, 0, -1))
    number, seen = 1_000, list[int]()
    stayed = set(rides)  # those that are there from the beginning to the end
    while page := plan(rides, SIZE, seen):
        seen += page
        if dice.random() < 0.5:
            number += 1
            rides.insert(0, number)
        if dice.random() < 0.5:
            gone = dice.choice(rides)
            rides.remove(gone)
            stayed.discard(gone)
    twice = sum(times - 1 for times in Counter(seen).values())
    return twice, len(stayed - set(seen))


def with_dice() -> None:
    print("1,000 guests read 1,000 rides each, 20 on a page")
    for name, plan in PLANS.items():
        dice = random.Random(510)
        results = [scroll(plan, dice) for _ in range(1_000)]
        twice, never = map(sum, zip(*results, strict=True))
        troubled = sum(1 for result in results if any(result))
        print(
            f"  {name:7}{twice:6,} rides twice{never:7,} never seen,"
            f" {troubled:5,} guests with a wrong list"
        )


def milliseconds(db: sqlite3.Connection, question: str, number: int) -> float:
    """The middle one of 101 rounds."""
    rounds = []
    for _ in range(101):
        start = perf_counter()
        db.execute(question, (number,)).fetchall()
        rounds.append((perf_counter() - start) * 1e3)
    return sorted(rounds)[50]


def times() -> None:
    """A million rides. How long does one page take, near the top and far down?"""
    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE rides (number INTEGER PRIMARY KEY, guest TEXT, cents INTEGER)"
    )
    rows = ((number, "ana", 325 + number % 900) for number in range(1, 1_000_001))
    db.executemany("INSERT INTO rides VALUES (?, ?, ?)", rows)
    skip = "SELECT * FROM rides ORDER BY number DESC LIMIT 20 OFFSET ?"
    after = "SELECT * FROM rides WHERE number < ? ORDER BY number DESC LIMIT 20"
    print("rides above       skip      after   milliseconds for one page")
    for above in (0, 1_000, 10_000, 100_000, 999_980):
        slow = milliseconds(db, skip, above)
        quick = milliseconds(db, after, 1_000_001 - above)
        print(f"{above:11,}{slow:11.3f}{quick:11.3f}")


if __name__ == "__main__":
    if sys.argv[1:] == ["times"]:
        times()
    else:
        by_hand()
        with_dice()
