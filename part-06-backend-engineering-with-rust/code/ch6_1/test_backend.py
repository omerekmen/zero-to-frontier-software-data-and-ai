"""The tests of the Python programs of this chapter. The server has its own tests, in Rust."""

import json
from graphlib import TopologicalSorter
from math import exp, factorial
from pathlib import Path

import pytest

from automat import COOKING, evening
from house import letter
from plan import AFTER, BEFORE, WISH, Station, fails, in_a_row, longest_chain, without

REAL = json.loads((Path(__file__).parent / "real" / "crates_io.json").read_text())


@pytest.mark.parametrize("ahead", [5, 10, 12, 15])
def test_the_kitchen_agrees_with_the_formula(ahead: int) -> None:
    """As long as nothing gets too old: a guest waits if `ahead` or more pieces are on their way."""
    enough = sum(exp(-COOKING) * COOKING**n / factorial(n) for n in range(ahead))
    assert evening(1, ahead).waited == pytest.approx(100 * (1 - enough), abs=0.5)


def test_nobody_throws_away_what_was_never_ready() -> None:
    nothing = evening(1, 0, guests=1_000)
    assert (nothing.waited, nothing.minutes, nothing.thrown_away) == (100, COOKING, 0)


def test_the_four_versions_of_half_a_second() -> None:
    after = without(WISH, AFTER)
    before = without(after, BEFORE)
    waits = [
        in_a_row(WISH),
        in_a_row(after),
        longest_chain(after),
        longest_chain(before),
    ]
    assert waits == [920, 550, 460, 340]


def test_side_by_side_is_never_slower() -> None:
    for gone in (set[str](), AFTER, BEFORE, AFTER | BEFORE):
        plan = without(WISH, gone)
        assert longest_chain(plan) <= in_a_row(plan)


def test_whoever_needs_somebody_who_is_gone_needs_his_needs() -> None:
    assert without(WISH, BEFORE)["bank: hold 7.20"].needs == ("is it hers?",)


def test_every_neighbour_can_let_her_down() -> None:
    plan = {"way back": Station(1, (), 0.9), "bank": Station(1, (), 0.5)}
    assert fails(plan) == pytest.approx(550)


def test_a_letter_ends_with_an_empty_line() -> None:
    assert letter("GET /things", "ana-17").endswith("Bearer ana-17\r\n\r\n")


def test_the_saved_numbers_of_crates_io() -> None:
    needs = REAL["needs"]
    order = list(TopologicalSorter(needs).static_order())  # it would find a circle
    assert order.index("crates_io") > order.index("crates_io_database")
    year = REAL["year"]
    assert year["by people, in the backend"] <= year["by people"]
