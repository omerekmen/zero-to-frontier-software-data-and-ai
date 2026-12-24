"""Every structure of this chapter against a simple one that is slow, but certainly right."""

import random
from pathlib import Path

import pytest

import city
import inside
import near
from bloom import Filter
from guess import MOST, guess
from hooks import Hooks
from lru import Memory
from pieces import in_pieces, is_sorted
from search import is_there, place
from soon import Heap
from sorting import merge_sort
from tree import depth, grow


@pytest.mark.parametrize("keys", [3, 40, 5_000])
def test_our_table_answers_like_a_dictionary(keys: int) -> None:
    dice = random.Random(keys)
    ours, theirs = Hooks(), dict[int, str]()
    for step in range(20_000):
        key = dice.randrange(keys) * dice.choice([1, 10, 20])
        if dice.random() < 0.6:
            ours[key] = theirs[key] = f"thing {step}"
        elif key in theirs:
            assert ours[key] == theirs.pop(key)
            del ours[key]
        else:
            with pytest.raises(KeyError):
                ours[key]
        assert ours.count == len(theirs)
    assert dict(filter(None, ours.hooks)) == theirs


def test_the_right_place_in_shelves_of_every_length() -> None:
    dice = random.Random(1)
    for size in range(40):
        shelf = sorted(dice.randrange(30) for _ in range(size))
        for number in range(-1, 32):
            assert place(shelf, number) == sum(other < number for other in shelf)
            assert is_there(shelf, number) == (number in shelf)


def test_twenty_questions_are_enough(capsys: pytest.CaptureFixture[str]) -> None:
    for number in (1, 2, 500_000, 500_001, 777_777, MOST):
        found, questions = guess(number)
        assert found == number and questions <= 20


@pytest.mark.parametrize("size", [0, 1, 2, 3, 10, 1_000])
def test_sorting_and_the_heap(size: int) -> None:
    dice = random.Random(size)
    numbers = [dice.randrange(size + 1) for _ in range(size)]
    assert merge_sort(numbers) == sorted(numbers)
    heap = Heap()
    for number in numbers:
        heap.push(number)
    assert [heap.pop() for _ in range(size)] == sorted(numbers)


def test_the_heap_with_people_who_come_and_go() -> None:
    dice, heap, slow = random.Random(1), Heap(), list[int]()
    for _ in range(5_000):
        if slow and dice.random() < 0.45:
            assert heap.pop() == min(slow)
            slow.remove(min(slow))
        else:
            slow.append(dice.randrange(1_000))
            heap.push(slow[-1])


def test_a_tree_from_sorted_numbers_is_a_list() -> None:
    assert depth(grow(list(range(500)))) == 500
    assert depth(grow([4, 2, 6, 1, 3, 5, 7, 4])) == 3


def test_the_wave_takes_the_shortest_way() -> None:
    small = city.build(9, 7, 0.35, 2)
    came_from = city.wave(small, (0, 0))
    steps = dict.fromkeys(small, 10**6) | {(0, 0): 0}
    for _ in small:  # as often as necessary: everybody asks his neighbours
        for here, others in small.items():
            steps[here] = min([steps[here], *(steps[there] + 1 for there in others)])
    for goal in small:
        assert (goal in came_from) == (steps[goal] < 10**6)
        if goal in came_from:
            assert len(city.way(came_from, goal)) - 1 == steps[goal]


@pytest.mark.parametrize("cars", [1, 10, 2_000])
def test_the_nearest_car_is_the_nearest(cars: int) -> None:
    dice, streets = random.Random(cars), near.Map(side=300)
    for car in range(cars):
        streets.move(car, (dice.uniform(0, 9_000), dice.uniform(0, 9_000)))
    for _ in range(200):
        here = dice.uniform(-500, 9_500), dice.uniform(-500, 9_500)
        assert streets.nearest(here) == near.look_at_all(streets.places, here)
        streets.move(
            dice.randrange(cars), (dice.uniform(0, 9_000), dice.uniform(0, 9_000))
        )


def test_the_filter_never_forgets() -> None:
    small = Filter(1_000)
    for number in range(1_000):
        small.add(str(number))
    assert all(str(number) in small for number in range(1_000))
    assert sum(str(number) in small for number in range(1_000, 11_000)) < 200


def test_the_memory_keeps_what_was_used_last() -> None:
    dice, memory, used = random.Random(1), Memory(10), list[int]()
    for step in range(5_000):
        key = dice.randrange(25)
        if dice.random() < 0.5:
            memory.put(key, str(step))
            used = [*(k for k in used if k != key), key][-10:]
        else:
            assert (memory.get(key) is not None) == (key in used)
            if key in used:
                used = [*(k for k in used if k != key), key]
        assert list(memory.things) == used


def test_a_file_is_sorted_in_pieces(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("pieces.PIECE", 100)
    dice = random.Random(1)
    lines = [f"{dice.randrange(10**6):06}\n" for _ in range(1_234)]
    source, goal = tmp_path / "rides", tmp_path / "sorted"
    source.write_text("".join(lines))
    in_pieces(source, goal)
    assert is_sorted(goal) and goal.read_text() == "".join(sorted(lines))


def test_we_read_the_memory_of_a_dictionary_correctly() -> None:
    table = {number * 7: "" for number in range(60)}
    hooks = inside.hooks(table)
    for entry, key in enumerate(table):
        ways = (inside.way(key, len(hooks), looks)[-1] for looks in range(1, 200))
        assert hooks.index(entry) in ways
