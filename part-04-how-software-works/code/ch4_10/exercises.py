"""The answers of the exercises that need a calculation or a simulation."""

import random
import statistics
from collections import deque
from collections.abc import Callable

type Choose = Callable[[list[int], list[float]], int]
dice = random.Random(1)


def simulate(choose: Choose, speeds: list[float], busy: float) -> list[float]:
    """People come at random moments, and each of them stands in the queue of one house.

    Returns how long they stay, if a usual house needs 1 for a typical question."""
    free_at = [0.0] * len(speeds)  # when has a house done everything in its queue?
    leave: list[deque[float]] = [
        deque() for _ in speeds
    ]  # and when does each one leave?
    stays, now = [], 0.0
    for _ in range(300_000):
        now += dice.expovariate(busy * sum(speeds))
        for queue in leave:
            while queue and queue[0] <= now:
                queue.popleft()
        house = choose([len(queue) for queue in leave], free_at)
        work = dice.expovariate(speeds[house])
        free_at[house] = max(now, free_at[house]) + work
        leave[house].append(free_at[house])
        stays.append(free_at[house] - now)
    return stays


def by_chance(open_questions: list[int], free_at: list[float]) -> int:
    return dice.randrange(len(free_at))


turn = 0


def in_turns(open_questions: list[int], free_at: list[float]) -> int:
    global turn
    turn += 1
    return turn % len(free_at)


def fewest_open(open_questions: list[int], free_at: list[float]) -> int:
    return open_questions.index(min(open_questions))


def one_queue_for_all(open_questions: list[int], free_at: list[float]) -> int:
    """Whoever is first in the queue goes to the house that is free first."""
    return free_at.index(min(free_at))


def show(speeds: list[float], busy: float) -> None:
    for choose in (by_chance, in_turns, fewest_open, one_queue_for_all):
        stays = simulate(choose, speeds, busy)
        slow = statistics.quantiles(stays, n=100)[-1]
        name = choose.__name__.replace("_", " ")
        print(f"  {name:20}{statistics.mean(stays):6.1f}{slow:12.1f}")


if __name__ == "__main__":
    print("Exercise 2")
    print(f"  average {3e6 / 86_400:.0f} per second", end=", ")
    print(f"in the three busy hours {1.5e6 / (3 * 3600):.0f}")
    print("Exercise 3")
    print(f"  each question stays {120 / 400:.1f} s")
    print("Exercise 4")
    print(f"  at most {4 / 0.008:.0f} per second", end=", ")
    print(f"and with 450 they are busy for {450 * 0.008 / 4:.0%} of the time")
    print("Exercise 13: four equal houses, busy for 80%   mean   one of 100")
    show([1, 1, 1, 1], 0.8)
    print("            one of four houses has half the speed")
    show([1, 1, 1, 0.5], 0.8)
    print("Exercise 14")
    for questions in (1, 30, 100):
        slow = 1 - 0.99**questions
        print(f"  {questions:3} questions: {slow:4.0%} of the pages are slow")
