"""The programs and numbers behind the answers. Arguments are not necessary."""

from collections import deque
from collections.abc import Sequence
from functools import cache

from evening import EVENING, Ride, choose, clock, income
from rules import fewest, largest_first
from typo import table
from way import SMALL, build, quickest, way


@cache
def ways(steps: int) -> int:
    """Exercise 1: up a staircase, one step or two at a time."""
    return 1 if steps < 2 else ways(steps - 1) + ways(steps - 2)


@cache
def calls(steps: int) -> int:
    """How often would `ways` run without its memory?"""
    return 1 if steps < 2 else 1 + calls(steps - 1) + calls(steps - 2)


def pack(things: list[tuple[int, int]], most: int) -> int:
    """Exercise 7: things with a weight and a reward, and a van for so many kilograms."""
    best = [0] * (most + 1)  # the highest reward for every weight so far
    for weight, reward in things:
        for load in range(most, weight - 1, -1):  # backwards, so nothing goes in twice
            best[load] = max(best[load], best[load - weight] + reward)
    return best[most]


def difference(old: Sequence[str], new: Sequence[str]) -> list[str]:
    """Exercise 8: what `git diff` says. A line comes or goes, but it never changes."""
    same = [[0] * (len(new) + 1) for _ in range(len(old) + 1)]
    for i, line in enumerate(old, start=1):
        for j, other in enumerate(new, start=1):
            same[i][j] = (
                same[i - 1][j - 1] + 1
                if line == other
                else max(same[i - 1][j], same[i][j - 1])
            )
    i, j, story = len(old), len(new), []
    while i or j:
        if i and j and old[i - 1] == new[j - 1]:
            i, j = i - 1, j - 1
            story.append("  " + old[i])
        elif j and (i == 0 or same[i][j - 1] >= same[i - 1][j]):
            j -= 1
            story.append("+ " + new[j])
        else:
            i -= 1
            story.append("- " + old[i])
    return story[::-1]


def busiest(requests: list[int], minutes: int) -> int:
    """Exercise 9: the most requests in a window of so many minutes. They are sorted."""
    window: deque[int] = deque()
    most = 0
    for now in requests:
        window.append(now)
        while window[0] <= now - minutes:
            window.popleft()
        most = max(most, len(window))
    return most


def parts[C](city: dict[C, dict[C, int]]) -> list[int]:
    """Exercise 10: how large are the parts that no street connects?"""
    seen: set[C] = set()
    sizes = []
    for start in city:
        if start in seen:
            continue
        seen.add(start)
        pile, size = [start], 0
        while pile:
            size += 1
            new = city[pile.pop()].keys() - seen
            seen |= new
            pile += new
        sizes.append(size)
    return sorted(sizes, reverse=True)


def fair(weights: list[int]) -> bool:
    """Exercise 15: can two vans carry exactly the same? Bit n of `sums` says whether
    some of the things weigh n kilograms together."""
    sums = 1
    for weight in weights:
        sums |= sums << weight
    half, rest = divmod(sum(weights), 2)
    return rest == 0 and bool(sums >> half & 1)


if __name__ == "__main__":
    print(f"1.  {ways(10)} ways, and {calls(40):,} calls for 40 steps")

    more = [*EVENING, Ride("H", clock("19:00"), clock("21:30"), 40)]
    chosen = choose(sorted(more, key=lambda ride: ride.end))
    print("3. ", *(ride.name for ride in chosen), income(chosen), "euros")

    coins = (12, 5, 1)
    amount = next(
        amount
        for amount in range(1, 100)
        if len(largest_first(coins, amount)) > len(fewest(coins, amount))
    )
    print("4. ", amount, largest_first(coins, amount), fewest(coins, amount))

    SMALL["Ben"]["C"] = SMALL["C"]["Ben"] = 4
    minutes, came_from = quickest(SMALL, "Ben")
    print("5. ", minutes, *way(came_from, "Ana"))

    for pause in (30, 60):
        later = [ride._replace(end=ride.end + pause) for ride in EVENING]
        chosen = choose(later)
        names = " ".join(ride.name for ride in chosen)
        print(f"6.  a break of {pause} minutes: {names} {income(chosen)} euros")

    things = [(6, 30), (3, 14), (4, 16), (2, 9), (5, 24)]
    print("7. ", pack(things, 10), "euros")

    old = ["price = 4", "price += distance", "return price"]
    new = ["price = 5", "price += distance", "price += tip", "return price"]
    print("8.", *difference(old, new), sep="\n    ")
    assert table(old, new)[-1][-1] == 2  # letters or lines: the same function

    print("9. ", busiest([0, 5, 20, 48, 55, 61, 62, 70, 90, 118], 60), "requests")
    sizes = parts(build(28, 12, 0.35, 5))
    print(f"10. {len(sizes)} parts, and their sizes are {sizes}")
    print("15.", fair([4, 7, 3, 8, 2, 6]), fair([4, 7, 3, 8, 2, 7]), fair([1, 1, 8]))
