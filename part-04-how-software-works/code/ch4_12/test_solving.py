"""Every quick program against a slow one that is certainly right, on many small examples."""

import math
import random
import re
from collections.abc import Callable
from itertools import combinations, pairwise, permutations
from pathlib import Path

import pytest

import cars
import deep
import exercises
import folders
import hills
import multiply
import patterns
import rules
import tasks
import together
import tour
import typo
import way
from evening import (
    RULES,
    an_evening,
    best,
    best_with_memory,
    by_rule,
    choose,
    income,
    possible,
    try_all,
)
from match import fits, fits_with_memory


@pytest.mark.parametrize("seed", range(40))
def test_the_best_evening(seed: int) -> None:
    dice = random.Random(seed)
    rides = an_evening(dice.randrange(11), dice)
    right = income(try_all(rides))
    assert best(rides, len(rides)) == best_with_memory(rides)[0] == right
    assert income(choose(rides)) == right and possible(choose(rides))
    for rule in RULES.values():
        assert income(by_rule(rides, rule)) <= right


def slow_coins(coins: tuple[int, ...], amount: int) -> int:
    if amount == 0:
        return 0
    return 1 + min(slow_coins(coins, amount - c) for c in coins if c <= amount)


@pytest.mark.parametrize("coins", [(5, 2, 1), (12, 6, 5, 1), (4, 3, 1)])
def test_the_fewest_coins(coins: tuple[int, ...]) -> None:
    for amount in range(17):
        paid = rules.fewest(coins, amount)
        assert sum(paid) == amount and len(paid) == slow_coins(coins, amount)
        assert sum(rules.largest_first(coins, amount)) == amount


def test_folders(tmp_path: Path) -> None:
    folders.make(tmp_path, folders.RIDES)
    assert folders.size(tmp_path) == folders.size_with_a_pile(tmp_path) == 159_000


@pytest.mark.parametrize("digits", [1, 2, 4, 8, 16, 32])
def test_large_numbers(digits: int) -> None:
    dice = random.Random(digits)
    for _ in range(50):
        a, b = (dice.randrange(10**digits) for _ in range(2))
        assert multiply.karatsuba(a, b, digits) == a * b
        assert multiply.four_parts(a, b, digits) == a * b


def slow_distance(a: str, b: str) -> int:
    if not a or not b:
        return len(a) + len(b)
    return min(
        slow_distance(a[1:], b) + 1,
        slow_distance(a, b[1:]) + 1,
        slow_distance(a[1:], b[1:]) + (a[0] != b[0]),
    )


def test_typing_mistakes() -> None:
    dice = random.Random(1)
    for _ in range(300):
        a, b = ("".join(dice.choices("abc", k=dice.randrange(6))) for _ in range(2))
        right = slow_distance(a, b)
        assert typo.distance(a, b) == typo.table(a, b)[-1][-1] == right
        assert len(typo.changes(a, b)) == right


def every_way(
    city: way.City[way.Crossing], here: way.Crossing
) -> dict[way.Crossing, int]:
    """Walks every way that never comes back to the same crossing."""
    best: dict[way.Crossing, int] = {}

    def go(here: way.Crossing, now: int, seen: set[way.Crossing]) -> None:
        best[here] = min(best.get(here, now), now)
        for there, minutes in city[here].items():
            if there not in seen:
                go(there, now + minutes, seen | {there})

    go(here, 0, {here})
    return best


@pytest.mark.parametrize("seed", range(10))
def test_the_quickest_way(seed: int) -> None:
    city = way.build(4, 3, 0.2, seed)
    minutes, came_from = way.quickest(city, (0, 0))
    assert minutes == every_way(city, (0, 0))
    for goal, right in minutes.items():
        assert way.takes(city, way.way(came_from, goal)) == right


def test_hills() -> None:
    costs = hills.city()
    fair = hills.with_heights(costs)
    for start, goal in permutations(costs, 2):
        owned = hills.DOWN * (hills.HEIGHT[goal] - hills.HEIGHT[start])
        right = hills.bellman_ford(costs, start, goal)
        assert hills.cheapest(fair, start, goal) + owned == right


def test_tasks_in_every_order() -> None:
    dice = random.Random(1)
    for _ in range(200):
        names = "abcdef"
        needs = {name: dice.sample(names, dice.choice([0, 0, 1, 2])) for name in names}
        possible_orders = [
            order
            for order in permutations(names)
            if all(
                order.index(n) < order.index(task)
                for task in names
                for n in needs[task]
            )
        ]
        if possible_orders:
            assert tuple(tasks.order(needs)) in possible_orders
        else:
            with pytest.raises(ValueError, match="a circle"):
                tasks.order(needs)


def test_cars() -> None:
    dice = random.Random(1)
    for size in range(60):
        rides = cars.a_day(size, dice)
        assert cars.one_walk(rides) == cars.at_every_start(rides)


def test_patterns() -> None:
    dice = random.Random(1)
    for size in range(1, 40):
        numbers = [dice.randrange(1, 9) for _ in range(size)]
        first, last = sorted(dice.randrange(size) for _ in range(2))
        assert patterns.Income(numbers).between(first, last) == sum(
            numbers[first : last + 1]
        )
        names = [str(number) for number in numbers]
        windows = [names[a : b + 1] for a in range(size) for b in range(a, size)]
        longest = max(len(w) for w in windows if len(set(w)) == len(w))
        assert patterns.without_repeats(names) == longest
        van = patterns.smallest_van(numbers, 3)
        assert patterns.tours(numbers, van) <= 3
        assert van == max(numbers) or patterns.tours(numbers, van - 1) > 3
        works = [(n, n + dice.randrange(5)) for n in dice.sample(range(80), size)]
        merged = patterns.closed_streets(works)
        assert all(a[1] < b[0] for a, b in pairwise(merged))
        closed = {
            hour for start, end in works for hour in range(2 * start, 2 * end + 1)
        }
        assert closed == {
            h for start, end in merged for h in range(2 * start, 2 * end + 1)
        }


def test_the_star() -> None:
    dice = random.Random(1)
    for _ in range(2_000):
        pattern = "".join(dice.choices("ab*?", k=dice.randrange(6)))
        text = "".join(dice.choices("ab", k=dice.randrange(7)))
        regex = pattern.replace("*", ".*").replace("?", ".")
        right = re.fullmatch(regex, text) is not None
        assert fits(pattern, text) == fits_with_memory(pattern, text)[0] == right


@pytest.mark.parametrize("number", [1, 2, 3, 6, 7])
def test_tours(number: int) -> None:
    for seed in range(10):
        places = tour.a_city(number, seed)
        right = tour.length(places, tour.try_all(places))
        assert math.isclose(tour.length(places, tour.with_memory(places)), right)
        first = tour.always_the_nearest(places)
        better = tour.improve(places, first)
        assert sorted(better) == list(range(number))
        assert right - 1e-9 <= tour.length(places, better)
        assert tour.length(places, better) <= tour.length(places, first) + 1e-9


def test_cars_for_everybody() -> None:
    dice = random.Random(1)
    for size in range(1, 7):
        minutes = together.a_moment(size, dice)
        right = min(
            sum(together.waiting(minutes, list(cars)))
            for cars in permutations(range(size))
        )
        assert sum(together.waiting(minutes, together.together(minutes))) == right


def test_boxes() -> None:
    boxes: deep.Box = [[], [[], [[]]], []]
    assert deep.count(boxes) == deep.count_with_a_pile(boxes) == 7
    assert deep.brackets("[[], [[], [[]]], []]") == 4


SMALL: dict[str, Callable[[], object]] = {
    "stairs": lambda: [exercises.ways(n) for n in range(7)] == [1, 1, 2, 3, 5, 8, 13],
    "busiest": lambda: exercises.busiest([0, 1, 59, 60], 60) == 3,
    "parts": lambda: exercises.parts({1: {2: 1}, 2: {1: 1}, 3: {}}) == [2, 1],
}


@pytest.mark.parametrize("name", SMALL)
def test_answers(name: str) -> None:
    assert SMALL[name]()


def test_the_van_and_the_two_vans() -> None:
    dice = random.Random(1)
    for size in range(9):
        things = [(dice.randrange(1, 9), dice.randrange(30)) for _ in range(size)]
        selections = [c for n in range(size + 1) for c in combinations(things, n)]
        right = max(
            sum(r for _, r in c) for c in selections if sum(w for w, _ in c) <= 15
        )
        assert exercises.pack(things, 15) == right
        weights = [weight for weight, _ in things]
        halves = [sum(w for w, _ in c) * 2 == sum(weights) for c in selections]
        assert exercises.fair(weights) == any(halves)


def test_two_versions_of_a_file() -> None:
    dice = random.Random(1)
    for _ in range(200):
        old, new = (dice.choices("abcd", k=dice.randrange(7)) for _ in range(2))
        story = exercises.difference(old, new)
        assert [line[2:] for line in story if line[0] != "+"] == old
        assert [line[2:] for line in story if line[0] != "-"] == new
