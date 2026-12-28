"""Tests for all programs of chapter 5.12."""

import random
from datetime import date
from itertools import permutations
from pathlib import Path

import pytest

import board
import door
import due
import friday
import look
import merge3
import morning
import notes
import one_line
import order
import people
import same_as_git
import stale
import three_jobs
import together
from batches import best, dice, halves, runs_for_each
from fourth_minute import price, repaired
from workshop import Workshop

HERE = Path(__file__).parent


def test_the_fourth_minute() -> None:
    assert [repaired(2500, m) - repaired(2500) for m in (3, 4, 5)] == [0, 30, 60]
    assert price(2500, 4) - price(2500, 3) == 120  # and nobody had asked for this


def test_one_by_one_is_never_later() -> None:
    rng = random.Random(1)
    for _ in range(200):
        jobs = sorted(rng.randint(1, 9) for _ in range(rng.randint(1, 6)))
        first, then = three_jobs.one_by_one(jobs), three_jobs.all_at_once(jobs)
        assert first[-1] == then[-1]
        assert all(a <= b for a, b in zip(first, then, strict=True))


def test_two_changes_fit_and_do_not_work() -> None:
    with Workshop() as shop:
        together.three_branches(shop)
        for branch in ("main", "metres", "hotels"):
            shop.git("switch", "-q", branch)
            assert shop.tests()[0]
        shop.git("merge", "-q", "--no-edit", "metres")  # no conflict
        assert shop.tests() == (False, "AssertionError: 501.0")


def test_the_door_keeps_main_green() -> None:
    with Workshop() as shop:
        together.three_branches(shop)
        assert door.knock(shop, "metres") == "is in"
        inside = shop.git("rev-parse", "main")
        assert door.knock(shop, "hotels").startswith("stays outside: ")
        assert shop.git("rev-parse", "main") == inside


def test_the_door_refuses_what_does_not_fit() -> None:
    with Workshop() as shop:
        shop.save("Five prices", {"list.py": one_line.BEFORE})
        for who, wishes in (("Lena", one_line.LENA), ("Selim", one_line.SELIM)):
            shop.git("switch", "-q", "-c", who, "main")
            shop.save("dearer", {"list.py": one_line.changed(wishes)}, who=who)
        assert door.knock(shop, "Lena") == "is in"
        assert door.knock(shop, "Selim") == "stays outside, it does not fit any more"


def test_our_merge_decides_like_git() -> None:
    found = same_as_git.compare(200, seed=1)
    assert found["no question"] == found["of these, the same text"] > 50
    assert found["questions"] == found["of these, Git asks, too"] > 50


def test_a_merge_does_not_care_who_is_who() -> None:
    rng = random.Random(3)
    for _ in range(300):
        base = [f"line {n}" for n in range(12)]
        one, two = (same_as_git.change(rng, base, who) for who in ("a", "b"))
        there, back = merge3.merge(base, one, two), merge3.merge(base, two, one)
        assert there[1] == back[1]
        assert there[0] == back[0] or there[1] > 0


def test_the_morning_report() -> None:
    with Workshop() as shop:
        morning.three_weeks(shop)
        rows = {row[0]: row[1:] for row in morning.report(shop)}
    assert rows["names"] == ("Lena", 20, 2, False, ["metres"])
    assert rows["hotels"] == ("Fatma", 4, 9, True, [])


def test_the_table_of_waiting_changes() -> None:
    found = stale.changes()
    assert len(found) == 4_000
    assert all(len(change.seen) == len(stale.DAYS) for change in found)
    assert {letter for change in found for letter in change.seen} == set(".xlL?")


def test_dice_and_friday() -> None:
    sure = friday.play([1, 2], [(1, 1)], 10)
    assert sure == [3.0] * 10
    assert friday.weekday(5) == "Fri"
    assert friday.weekday(5.2) == "Mon of week 2"
    futures = friday.play(friday.STEPS, friday.PAST)
    mean = sum(real / said for said, real in friday.PAST) / len(friday.PAST)
    assert sum(futures) / len(futures) == pytest.approx(5 * mean, rel=0.01)


@pytest.mark.parametrize("limit", [5, 8, 21])
def test_the_law_of_little(limit: int) -> None:
    cards, finished, days = board.play(limit)
    assert cards == pytest.approx(finished / 5 * days, rel=0.02)


def test_a_limit_costs_no_work() -> None:
    assert board.play(8)[1] == pytest.approx(board.play(70)[1], rel=0.01)
    assert board.play(5)[1] < 0.75 * board.play(8)[1]


def test_the_rule_is_the_best_order() -> None:
    rng = random.Random(4)
    for _ in range(40):
        wishes = {
            name: (rng.randint(1, 6), rng.randint(1, 900)) for name in order.WISHES
        }

        def cost(names: tuple[str, ...], table: order.Wishes = wishes) -> int:
            ends = three_jobs.one_by_one([table[name][0] for name in names])
            pairs = zip(names, ends, strict=True)
            return int(sum(end * table[name][1] for name, end in pairs))

        best_cost = min(map(cost, permutations(wishes)))
        assert cost(tuple(order.by_rule(wishes))) == best_cost


def test_notes_with_a_version_disappear() -> None:
    dated, plain = (notes.left("scikit-learn", k) for k in ("with a version", "a note"))
    assert max(dated[year] for year in range(2022, 2026)) < 0.03
    assert min(plain[year] for year in range(2022, 2026)) > 0.6


def test_notes_turn_red_on_their_day() -> None:
    folder = HERE / "shortcuts"
    assert len(due.check(folder, date(2027, 2, 14))) == 1  # the one without a day
    assert len(due.check(folder, date(2027, 2, 15))) == 2


@pytest.mark.parametrize(("every", "turn"), [(60, 480), (480, 480), (2_000, 480)])
def test_the_loss_is_what_the_dice_say(every: float, turn: float) -> None:
    said = look.loss(every, 15, turn)
    assert look.dice(every, 15, turn) == pytest.approx(said, rel=0.03)


def test_the_square_root_is_nearly_the_best() -> None:
    for wait, turn in look.WAYS.values():
        best_loss = min(look.loss(n, wait, turn) for n in range(1, 10_000, 3))
        assert look.loss(look.rule(wait, turn), wait, turn) < 1.02 * best_loss


def test_batches() -> None:
    assert best(1 / 100) == 11
    assert runs_for_each(1, 0.3) == 1
    assert halves([True] * 8) == 1
    assert halves([True] * 7 + [False]) == 7
    assert dice(8, 1 / 50) < runs_for_each(8, 1 / 50)


def test_new_people_help_only_beyond_the_border() -> None:
    for new in (1, 3, 5):
        assert people.finished(people.border(), 7, new) == pytest.approx(4.5)
        assert people.finished(4, 7, new) > 4
        assert people.finished(6, 7, new) < 6
