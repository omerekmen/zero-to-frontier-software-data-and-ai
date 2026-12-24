"""Everything that the chapter promises."""

import ast
import random
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

import exercises
import jumps
import measure
import old
from crumbs import TotalCalculator
from invoice import (
    BrokenFileError,
    Ride,
    invoice,
    one_of,
    read_number,
    read_rides,
    total,
)
from layout import CODE, layout, parse
from lint import lint
from month import invent_month
from steps import (
    step_1_names,
    step_2_numbers,
    step_3_leave_early,
    step_4_functions,
    step_5_say_it,
)
from which_300 import FIRST, SECOND, last_line

HERE = Path(__file__).parent
STEPS = [step_1_names, step_2_numbers, step_3_leave_early, step_4_functions]
BROKEN = [
    "",
    "2026-11-07 12:00,city,7.0,done,",
    "2026-11-07 12:00,city,seven,done,",
    "2026-11-07 12:00,city,7,cancelled,",
    "seven o'clock,city,7,done,",
    "the end",
]


def month_with_mistakes(seed: int) -> list[str]:
    dice = random.Random(seed)
    lines = invent_month(dice.randrange(45), seed)
    for _ in range(dice.randrange(4)):
        lines.insert(dice.randrange(len(lines) + 1), dice.choice(BROKEN))
    return lines


def write(folder: Path, lines: list[str]) -> Path:
    path = folder / "month.csv"
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.mark.parametrize("step", STEPS)
def test_no_step_changes_a_single_letter(step):
    for seed in range(500):
        lines = month_with_mistakes(seed)
        assert step.invoice(lines) == old.calc(lines), seed


@pytest.mark.parametrize("program", [invoice, step_5_say_it.invoice])
def test_the_finished_program_agrees_on_good_files(program, tmp_path: Path):
    for seed in range(200):
        lines = invent_month(seed % 45, seed)
        assert program(read_rides(write(tmp_path, lines))) == old.calc(lines)


def test_the_crumbs_find_the_same_sum(tmp_path: Path):
    for seed in range(100):
        rides = read_rides(write(tmp_path, invent_month(seed % 45, seed)))
        assert TotalCalculator(rides).total() == total(rides)


@pytest.mark.parametrize("line", BROKEN[1:])
def test_a_broken_line_is_named(line: str, tmp_path: Path):
    lines = [*invent_month(3, seed=1), line]
    if "7.0" in line:
        assert len(read_rides(write(tmp_path, lines))) == 4
        return
    with pytest.raises(BrokenFileError, match=r"^line 5: ") as caught:
        read_rides(write(tmp_path, lines))
    assert str(caught.value).count("\n") == 0


def test_all_problems_come_at_once(tmp_path: Path):
    lines = [*invent_month(2, seed=1), BROKEN[2], BROKEN[4]]
    with pytest.raises(BrokenFileError) as caught:
        read_rides(write(tmp_path, lines))
    first, second = str(caught.value).split("\n")
    assert first == "line 4: the kilometres must be a whole number, and not 'seven'"
    assert second.startswith("line 5: ")


@pytest.mark.parametrize("text", ["", "7.5", "-7", "seven", "7 ", "²"])
def test_only_whole_numbers(text: str):
    with pytest.raises(
        ValueError, match="the seconds must be a whole number, and not "
    ):
        read_number("seconds", text)


def test_only_known_words():
    assert one_of(("city", "airport"), "city") == "city"
    with pytest.raises(ValueError, match="'boat' is neither city nor airport"):
        one_of(("city", "airport"), "boat")


def test_step_5_refuses_the_new_app_and_the_finished_program_knows_it():
    def run(program: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, program, "november.csv"]
        return subprocess.run(
            command, cwd=HERE, capture_output=True, text=True, check=False
        )

    strict, finished = run("steps/step_5_say_it.py"), run("invoice.py")
    assert (strict.returncode, strict.stdout) == (1, "")
    assert strict.stderr.count("line ") == 54
    assert (finished.returncode, finished.stderr) == (0, "")
    assert finished.stdout.endswith("4117.50\n")


def test_which_300():
    assert [
        last_line(),
        last_line(FIRST),
        last_line(SECOND),
        last_line(FIRST, SECOND),
    ] == [f"to pay {euros:18.2f}" for euros in (3727.95, 3714.45, 3746.85, 3728.85)]


def test_a_name_lives_until_it_is_needed_for_the_last_time():
    code = "def f(a, b):\n    c = a\n    for d in b:\n        c = c + d\n    return c\n"
    (function,) = measure.functions(ast.parse(code))
    assert measure.lives(function) == {
        "a": (1, 2),
        "b": (1, 3),
        "c": (2, 5),
        "d": (3, 4),
    }
    assert measure.in_mind(function) == [2, 3, 3, 2, 1]


def test_an_elif_is_not_deeper_than_its_if():
    flat = "if a:\n    go()\nelif b:\n    go()\nelse:\n    go()\n"
    deep = "if a:\n    go()\nelse:\n    if b:\n        go()\n"
    assert (measure.depth(ast.parse(flat)), measure.depth(ast.parse(deep))) == (1, 2)


def test_a_place_with_a_number_counts_as_well():
    code = "def f(a):\n    x = a.split()\n    print(x[1])\n    print(x[0], x['name'])\n"
    (function,) = measure.functions(ast.parse(code))
    assert measure.lives(function)["x[1]"] == (2, 3)
    assert "x['name']" not in measure.lives(function)
    assert max(measure.in_mind(function)) == 4


def test_the_linter():
    assert len(lint((HERE / "old.py").read_text())) == 25
    assert lint((HERE / "invoice.py").read_text()) == []


@pytest.mark.parametrize(
    ("code", "remark"),
    [
        ("def f():\n    return 1\n    return 0\n", (3, "no way leads to this line")),
        ("def f(a):\n    return 1\n", (1, "nobody uses a")),
        ("def f():\n    return 7\n", (2, "what does 7 mean?")),
        ("# a = 1\n", (1, "this comment is old code")),
        (
            "try:\n    go()\nexcept OSError:\n    pass\n",
            (3, "here an error disappears without a word"),
        ),
    ],
)
def test_every_rule(code: str, remark: tuple[int, str]):
    assert lint(code) == [remark]


def test_comments_for_people_are_fine():
    assert lint("# after 23:00\n# 5 percent off\n# a quarter more\nprice = 0\n") == []


def test_the_formatter_never_changes_the_meaning():
    for width in range(100):
        text = layout(parse(CODE), width)
        assert ast.dump(parse(text)) == ast.dump(parse(CODE))
        assert layout(parse(text), width) == text


def test_how_much_one_must_read():
    lengths = {}
    for name, (file, start, goal) in jumps.QUESTIONS.items():
        path = jumps.way(ast.parse((HERE / file).read_text()), start, goal)
        lengths[name] = len(path)
    assert lengths == {"old": 1, "finished": 2, "crumbs": 6}


def test_the_voucher_stays_the_same_without_the_tangle():
    for hour in range(24):
        for cancelled in (True, False):
            for seconds in (0, 299, 300, 301, 900):
                ride = Ride(datetime(2026, 11, 7, hour), False, 5, cancelled, seconds)
                assert exercises.voucher(ride) == exercises.voucher_in_a_tangle(ride)


def test_the_second_argument_needs_its_name():
    assert exercises.is_free(300, cancelled=True)
    with pytest.raises(TypeError):
        exercises.is_free(300, True)


@pytest.mark.parametrize("line", ["late == True", "True == late", "late is not False"])
def test_the_new_rule_sees_both_sides(line: str):
    assert len(list(exercises.compared_with_true(ast.parse(line)))) == 1
