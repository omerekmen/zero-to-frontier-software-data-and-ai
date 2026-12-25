"""Everything that chapter 5.6 promises about its programs."""

import datetime
import random
from fractions import Fraction
from importlib import import_module
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

import clash
import cost
import equal
import exercises
import finished
import leaving
import paper
import stairs
import stepsize
from attic import CHANGES, NOW, build, git
from both import both
from cellar import night as old
from hotspots import recent_changes
from hunt import first_bad
from net import mistakes, module, notices
from nights import HERE, NOVEMBER, Answer, Night, invented, load, play
from red.again import result
from rename import Refused, functions, rename, same
from walk import proven

ALL = [*load(HERE / "november.txt"), *load(HERE / "invented.txt")]
STEPS = sorted(file.stem for file in (HERE / "steps").glob("*.py"))
OLD = (HERE / "cellar" / "night.py").read_text()
SUNDAY, MONDAY = datetime.date(2026, 11, 1), datetime.date(2026, 11, 2)


# the net


def test_the_record_is_what_the_old_program_says() -> None:
    assert all(play(old, night) == answer for night, answer in ALL)


@pytest.mark.parametrize("step", STEPS)
def test_after_every_step_all_nights_are_the_same(step: str) -> None:
    program = import_module(f"steps.{step}")
    assert all(play(program, night) == answer for night, answer in ALL)


@pytest.mark.parametrize("name", ["step_3", "tidy"])
def test_two_attempts_are_green_in_november_and_still_wrong(name: str) -> None:
    assert result(name, "november") == {"green": 30}
    assert result(name, "invented")["green"] < 300


def test_nobody_can_notice_three_of_the_mistakes() -> None:
    left = [
        mutant.old
        for mutant, program in mistakes()
        if not any(notices(program, *one) for one in ALL)
    ]
    assert left == ["f.close()", "f.close()", "g.close()"]


def test_debts_are_a_diary() -> None:
    """Our nights cannot see this, because each of them gets an empty folder."""
    lines = {}
    for program in (old, finished, paper):
        with TemporaryDirectory() as folder:
            Path(folder, "rides.txt").write_text("4;cash;1000\n")
            program.go(folder)
            program.go(folder)
            lines[program.__name__] = Path(folder, "debts.txt").read_text().count("4;")
    assert lines == {"cellar.night": 2, "finished": 2, "paper": 1}


# the wish


def test_an_electric_car_pays_15_percent() -> None:
    assert finished.fee_for("4", 1240) == 186
    assert finished.fee_for("5", 1240) == 248
    assert finished.fee_for("17", 1240) == 0


def test_the_wish_changes_only_what_it_should() -> None:
    before = import_module(f"steps.{STEPS[-1]}")
    for night, _ in ALL:
        with TemporaryDirectory() as folder:
            Path(folder, "rides.txt").write_text(night.rides)
            rides = before.read(folder)
        one, two = (p.settle(rides, night.today) for p in (before, finished))
        assert {d for d in one if one[d] != two[d]} <= finished.ELECTRIC
        assert all(two[driver] >= one[driver] for driver in one)


# the sheet of paper


def test_the_first_stair_is_the_sheet_of_paper() -> None:
    for night, _ in ALL:
        assert play(paper, night) == stairs.answer(night, set())


def test_at_the_top_everything_is_known() -> None:
    known = {name for name, _ in stairs.RULES}
    assert all(stairs.answer(night, known) == answer for night, answer in ALL)


def test_the_new_program_would_have_paid_too_much_in_november() -> None:
    differences = [cents for _, cents in cost.differences(old, paper)]
    assert (sum(map(bool, differences)), len(differences)) == (145, 211)
    assert sum(cents for cents in differences if cents > 0) == 163_995


# small numbers


def test_a_fifth_is_20_percent_for_every_price_up_to_10_000_euros() -> None:
    assert all(int(cents * 0.2) == cents // 5 for cents in range(1_000_001))


def test_the_pairs_of_the_worked_example() -> None:
    found = [equal.counterexample(pair) for pair in equal.PAIRS]
    assert found == [None, (0,), (1, 4), (0,), (2, 10), None, (1,)]


def test_the_formula_is_near_the_best_step() -> None:
    for test in stepsize.TESTS.values():
        best = min(range(1, 201), key=lambda n: stepsize.minutes(n, test))
        assert stepsize.rule(test) == pytest.approx(best, rel=0.2)


# the tool


def change(source: str, old_name: str, new_name: str) -> str:
    return rename(source, functions(source)[0], old_name, new_name)


@pytest.mark.parametrize(
    ("source", "old_name", "new_name", "reason"),
    [
        ("def f(a):\n    return a\n", "a", "b", "callers"),
        ("def f():\n    a = 1\n    return a + b\n", "a", "b", "already"),
        ("def f():\n    a = 1\n    return lambda: a\n", "a", "b", "inside"),
        ("def f():\n    a = 1\n    return locals()\n", "a", "b", "look up"),
        ("def f():\n    a = 1\n", "a", "class", "no name"),
        ("def f():\n    return a\n", "a", "b", "no such"),
        ("def f():\n    import os as a\n    return a\n", "a", "b", "not be the same"),
    ],
)
def test_the_tool_refuses(
    source: str, old_name: str, new_name: str, reason: str
) -> None:
    with pytest.raises(Refused, match=reason):
        change(source, old_name, new_name)


def test_the_tool_changes_only_the_variable() -> None:
    source = 'def f(x):\n    é = "a"; a = x.a; return f"{a} a", dict(a=a)  # a\n'
    wanted = 'def f(x):\n    é = "a"; b = x.a; return f"{b} a", dict(a=b)  # a\n'
    assert change(source, "a", "b") == wanted


def test_the_proof_does_not_care_about_the_order_of_a_set() -> None:
    assert same(frozenset(["a", "b", "c"]), frozenset(["c", "b", "a"]))
    assert not same(frozenset([1]), frozenset([True]))


def test_a_name_can_change_the_instructions() -> None:
    one = clash.instructions(clash.PROGRAM)
    two = clash.instructions(
        clash.PROGRAM.replace("types.", "kinds.").replace("types =", "kinds =")
    )
    assert [step for step in one if step != "PUSH_NULL"] == two


def test_only_new_names_and_hints_are_proven() -> None:
    files = [HERE / "cellar" / "night.py", *sorted((HERE / "steps").glob("*.py"))]
    results = [proven(a, b) for a, b in pairwise(files)]
    assert results == [True, *[False] * 7, True]


# the history


def test_every_old_version_is_a_program() -> None:
    with TemporaryDirectory() as folder:
        home = Path(folder)
        build(home)
        assert git(home, "rev-list", "--count", "HEAD").strip() == str(len(CHANGES))
        assert git(home, "show", "HEAD:night.py") == NOW
        ordinary = Night(MONDAY, "5;card;1000\n17;cash;1000\n")
        first = module(
            git(home, "show", "HEAD~5:night.py").replace(
                "def go", "import datetime\ndef go", 1
            )
        )
        assert play(first, ordinary) == Answer("5;800\nSUM;800\n", "")


def test_git_finds_the_change_with_seven_questions() -> None:
    questions, found = first_bad()
    assert (len(questions), found) == (7, "63 Tidy up a little")


def test_the_list_of_changes_is_complete() -> None:
    assert sum(recent_changes().values()) > 900


# the rest


def test_the_old_program_answers_even_if_the_new_one_crashes() -> None:
    notes: list[tuple[int, object]] = []

    def right(n: int) -> int:
        return n + 1

    def broken(n: int) -> int:
        raise ValueError(n)

    ask = both(right, broken, notes)
    assert ask(1) == 2
    assert len(notes) == 1


def test_whoever_still_calls_the_old_function_is_told() -> None:
    with pytest.warns(DeprecationWarning, match="fee_for"):
        assert leaving.month() == leaving.fee_for("nobody", 1240)


def test_the_answers_to_the_exercises() -> None:
    assert [exercises.first_difference(name) for name in exercises.PAIRS] == [
        5,
        1,
        None,
    ]
    assert exercises.two_ways("a\x0cb") == (["a\x0cb"], ["a", "b"])


def test_a_fifth_is_not_20_percent_for_ever() -> None:
    price = exercises.first_price()
    assert price == 3 * 2**51
    assert Fraction(0.2) - Fraction(1, 5) == Fraction(1, 5 * 2**54)
    dice = random.Random(15)
    smaller = [dice.randrange(price) for _ in range(10_000)]
    assert not any(exercises.differ(cents) for cents in smaller)
    assert not any(exercises.differ(cents) for cents in range(price - 10_000, price))


def test_the_dice_always_throw_the_same_nights() -> None:
    assert invented(random.Random(1)) == invented(random.Random(1))
    assert NOVEMBER[0] == SUNDAY
    assert SUNDAY.weekday() == 6
    assert OLD.count('"17"') == 2
