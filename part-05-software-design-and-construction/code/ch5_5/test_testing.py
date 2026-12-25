"""Who tests the tests? Everything that chapter 5.5 promises about its programs."""

import ast
import random
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

import exercises
import fee
import flaky
import green
import late
import pairs
import search
from corner import TESTS, notices
from game import BILLS, EXAMPLES, ROUNDS, fair
from lines import lines_of, lines_that_run
from mutants import mutants
from runner import run
from split.round_4 import split

HERE = Path(__file__).parent


# the rule for a bill


@given(cents=st.integers(0), people=st.integers(1, 500))
def test_a_bill_is_split_fairly(cents: int, people: int) -> None:
    parts = split(cents, people)
    assert len(parts) == people
    assert sum(parts) == cents
    assert max(parts) - min(parts) <= 1


@given(cents=st.integers(-(10**9), -1), people=st.integers(1, 500))
def test_the_rule_also_holds_if_money_goes_back(cents: int, people: int) -> None:
    assert fair(split, cents, people)


@pytest.mark.parametrize("number", [1, 2, 3, 4])
def test_every_round_passes_the_examples_so_far(number: int) -> None:
    for bill, parts in EXAMPLES[:number]:
        assert ROUNDS[number - 1](*bill) == parts


def test_only_the_last_round_is_right() -> None:
    right = [sum(fair(program, *bill) for bill in BILLS) for program in ROUNDS]
    assert right == [1, 72, 114, 200]


def test_the_function_of_the_last_chapter_still_loses_cents() -> None:
    sys.path.insert(0, str(HERE.parent / "ch5_4" / "today"))
    strategy = __import__("strategy")
    assert strategy.equal_parts({"ana": 1, "ben": 0}) == [0, 0]


# breaking programs on purpose


def test_two_tests_in_the_middle_and_three_in_the_corner() -> None:
    seen = [notices(m.program) for m in mutants(Path("fee.py").read_text())]
    assert sum(found["A"] or found["B"] for found in seen) == 3
    assert all(found["C"] or found["D"] or found["E"] for found in seen)
    assert not any(notices(Path("fee.py").read_text()).values())


@pytest.mark.parametrize(
    ("line", "changes"),
    [
        ("x = 300", ["300 -> 301"]),
        ("x = True", ["True -> False"]),
        ("a <= b or c", ["or -> and", "<= -> <"]),
        ("x = a * b - c", ["- -> +", "* -> //"]),
        ("shelf.close()", ["left out"]),
        ("x = 'words are left alone'", []),
        ("x = a < b < c", []),
    ],
)
def test_what_can_be_broken(line: str, changes: list[str]) -> None:
    assert [str(mutant) for mutant in mutants(line)] == changes


def test_a_broken_program_differs_in_one_line() -> None:
    source = ast.unparse(ast.parse(Path("mutants.py").read_text()))
    for mutant in mutants(source):
        pairs_of_lines = zip(
            source.splitlines(), mutant.program.splitlines(), strict=True
        )
        assert sum(old != new for old, new in pairs_of_lines) == 1


# which lines have run


def test_two_tests_run_every_line_of_the_rule(tmp_path: Path) -> None:
    text = (HERE / "fee.py").read_text()
    file = str(tmp_path / "copy_of_fee.py")
    code = compile(text, file, "exec")

    def work(*tests: str) -> Callable[[], None]:
        def run_them() -> None:
            names: dict[str, Any] = {}
            exec(code, names)  # noqa: S102 - our own program
            for test in tests:
                args, want = TESTS[test]
                assert names["fee"](*args) == want

        return run_them

    everything = lines_of(code)
    assert everything - lines_that_run([file], work("A", "B"))[file] == set()
    assert len(everything - lines_that_run([file], work("A"))[file]) == 1


# looking for counterexamples


def test_the_search_ends_where_no_smaller_bill_is_wrong() -> None:
    for seed in range(100):
        way = search.search(search.fair, (0, 1), (20_000, 50), seed)
        assert not any(search.fair(*case) for case in way)
        assert all(search.fair(*case) for case in search.smaller(way[-1], (0, 1)))


def test_the_search_finds_nothing_if_nothing_is_wrong() -> None:
    assert search.search(lambda a, b: a + b == b + a, (0, 0), (9, 9), 5) == []


def test_only_the_border_is_different() -> None:
    different = {
        (seconds, minutes)
        for seconds in range(290, 311)
        for minutes in range(13)
        if fee.fee(seconds, minutes) != late.fee(seconds, minutes)
    }
    assert different == {(300, minutes) for minutes in range(11)}


# a small pytest


def test_the_small_pytest_says_both_sides() -> None:
    [problem] = run(HERE / "red" / "round_2.py")
    assert problem == "test_one_cent_is_left: AssertionError: [3, 3, 3] and [4, 3, 3]"


def test_the_small_pytest_goes_on_after_a_crash(tmp_path: Path) -> None:
    file = tmp_path / "tests.py"
    file.write_text("def test_a():\n    1 / 0\n\ndef test_b():\n    assert 1 == 2\n")
    assert run(file) == [
        "test_a: ZeroDivisionError: division by zero",
        "test_b: AssertionError: 1 and 2",
    ]


def test_both_sides_are_only_worked_out_once(tmp_path: Path) -> None:
    file = tmp_path / "tests.py"
    file.write_text(
        "heard = []\n\ndef test_a():\n    assert heard.append(1) == len(heard)\n"
    )
    assert run(file) == ["test_a: AssertionError: None and 1"]


# what many tests say


@pytest.mark.parametrize("tests", [10, 100, 1000, 10_000])
def test_three_divided_by_the_number_of_tests(tests: int) -> None:
    rate = green.worst(tests)
    assert (1 - rate) ** tests == pytest.approx(0.05)
    assert 0.86 * 3 / tests < rate < 3 / tests


def test_false_alarms_against_a_simulation() -> None:
    dice = random.Random(5)
    red = sum(any(dice.random() < 0.01 for _ in range(100)) for _ in range(4000))
    assert red / 4000 == pytest.approx(flaky.false_alarm(100, 0.01), abs=0.02)


def test_the_chosen_orders_meet_every_pair() -> None:
    tests = pairs.tests_for_all_pairs(5)
    met = set().union(*(pairs.inside(test, 2) for test in tests))
    assert met == pairs.groups(2)
    assert len(tests) < 30


def test_the_answers_to_the_exercises(capsys: pytest.CaptureFixture[str]) -> None:
    exercises.main()
    assert capsys.readouterr().out == Path("exercises.out").read_text()
