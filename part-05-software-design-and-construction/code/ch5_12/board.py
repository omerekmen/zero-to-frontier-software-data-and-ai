"""A board for seven people. How many cards may be open at the same time?"""

import heapq
import random
from collections import deque

PEOPLE = 7
WORK = (2, 4, 6, 8, 20)  # hours for one card, 8 on average
REVIEW = 1.0  # hour, and somebody else has to do it
WEEK = 40.0  # hours


def play(
    limit: int, read_first: bool = False, weeks: int = 1_000
) -> tuple[float, float, float]:
    """Cards open on average, cards finished in a week, days from start to end."""
    rng = random.Random(512)
    people = [(0.0, person) for person in range(PEOPLE)]
    waiting: deque[tuple[float, int]] = deque()  # when was it begun, and by whom?
    in_work: dict[int, tuple[str, float, int]] = {}
    is_open, clock, area = 0, 0.0, 0.0
    lives: list[float] = []
    while clock < weeks * WEEK:
        now, person = heapq.heappop(people)
        area += is_open * (now - clock)
        clock = now
        what, begun, author = in_work.pop(person, ("nothing", 0.0, person))
        if what == "write":
            waiting.append((begun, author))
        elif what == "read":
            is_open -= 1
            lives.append(clock - begun)

        # Most people would rather begin something new than read the work of others.
        others = [card for card in waiting if card[1] != person]
        if is_open < limit and not (read_first and others):
            is_open += 1
            in_work[person] = ("write", clock, person)
            hours = float(rng.choice(WORK))
        elif others:
            waiting.remove(others[0])
            in_work[person] = ("read", *others[0])
            hours = REVIEW
        else:
            hours = 0.25  # look again in a quarter of an hour
        heapq.heappush(people, (clock + hours, person))
    return area / clock, len(lives) / weeks, sum(lives) / len(lives) / 8


def main() -> None:
    print("at most       open    finished in a week    days from start to end")
    for limit in (3, 5, 7, 8, 10, 14, 21, 35, 70):
        cards, finished, days = play(limit)
        print(f"{limit:4} cards{cards:9.1f}{finished:14.1f}{days:22.1f}")
    cards, finished, days = play(70, read_first=True)
    print(
        f"{70:4} cards{cards:9.1f}{finished:14.1f}{days:22.1f}   read first, then begin"
    )


if __name__ == "__main__":
    main()
