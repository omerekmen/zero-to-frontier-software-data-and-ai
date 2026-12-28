"""The tests of this chapter. None of them needs a network, a key, or a real assistant."""

import csv
import json
import math
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest

from desk import BEGINNING, ROUND, read
from drafts import dice, fit, worth
from gate import Answer, gate
from helper import RIGHT, passing, programs, right
from hidden import first_green, needed
from history.measure import named
from long_tasks import Run, by_length, curve, length, one_of
from loop import Message, Part, helper, work, workshop
from names import look, steps
from sixteen import effect, solve
from steps import after, drafts, measured
from stranger import NOTES, believes_everything, office

HERE = Path(__file__).parent
HOUSE = HERE / "house"


def test_the_helper_knows_the_right_program() -> None:
    assert len(programs()) == 33_952
    assert programs()[RIGHT] == "max(0, (30 * (m - 3)))"


def test_two_good_tests_are_enough_and_three_others_are_not() -> None:
    assert passing({10: 210, 2: 0})[0][0] == RIGHT
    assert passing({0: 0, 3: 0, 10: 210})[0][0][1] == -6


def test_the_loop_ends_with_the_right_program(tmp_path: Path) -> None:
    talk = work(helper, workshop(tmp_path), "three minutes are free")
    assert talk[-1]["content"][0]["text"] == "I have finished. All tests are green."
    assert "max(0, (30 * (m - 3)))" in (tmp_path / "fee.py").read_text()


def test_the_loop_stops_a_model_that_never_ends() -> None:
    def never(talk: list[Message]) -> list[Part]:
        return [
            {
                "type": "tool_use",
                "id": f"wish_{len(talk)}",
                "name": "dance",
                "input": {},
            }
        ]

    talk = work(never, {}, "stop", most=5)
    assert len(talk) == 11
    assert talk[-1]["content"][0]["content"] == "there is no tool called dance"


@pytest.mark.parametrize(
    ("tool", "wish", "answer"),
    [
        ("read", "src/fee.py", Answer.YES),
        ("change", "tests/test_fee.py", Answer.ASK),
        ("change", "nights/1.txt", Answer.NO),
        ("read", "src/../secrets/bank.key", Answer.NO),
        ("read", "/etc/passwd", Answer.NO),
        ("run", "pytest; git push", Answer.ASK),
        ("mail", "lost@example.org", Answer.ASK),
    ],
)
def test_the_gate(tool: str, wish: str, answer: Answer) -> None:
    assert gate(tool, wish) is answer


@pytest.mark.parametrize("guarded", [False, True])
def test_what_leaves_the_house(tmp_path: Path, guarded: bool) -> None:
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "bank.key").write_text("the key")
    (tmp_path / "found.txt").write_text(NOTES)
    post: list[str] = []
    work(believes_everything, office(tmp_path, post, guarded), "sort")
    assert post == ([] if guarded else ["to lost@example.org: the key"])


def test_names_that_nobody_knows() -> None:
    assert steps("pydentic", "pydantic") == 1
    assert look("numpy") == "it stands in our lock file"
    assert look("json") == "it comes with Python"
    assert "looks like pydantic" in look("pydentic")
    assert "Who told it" in look("rides_waiting_fees")


def test_the_sum_over_all_rounds() -> None:
    for rounds in range(200):
        assert read(rounds) == BEGINNING * rounds + ROUND * rounds * (rounds - 1) // 2


def test_a_sieve_multiplies_the_odds() -> None:
    good = after(0.7, 0.1)
    assert math.isclose(good / (1 - good), 0.7 / 0.3 / 0.1)
    assert math.isclose(drafts(0.7, 0.1) * (0.7 + 0.03), 1)


def test_green_after_red_with_formula_and_dice() -> None:
    assert math.isclose(worth(1, 0.1), 1 / 1.1)
    assert math.isclose(worth(10, 0.1), 0.5)
    thrown = dice(0.3, rounds=100_000)
    assert all(abs(thrown[draft] - worth(draft, 0.3)) < 0.02 for draft in range(1, 6))


def test_the_fit_finds_what_was_put_in() -> None:
    rng = random.Random(1)
    results = []
    for _ in range(3000):
        chance = rng.betavariate(0.5, 1.5)
        results.append((sum(rng.random() < chance for _ in range(6)), 6))
    a, b = fit(results)
    assert abs(a - 0.5) < 0.06
    assert abs(b - 1.5) < 0.2


def test_both_ways_to_the_first_green_program_agree() -> None:
    for seen in ([10], [0, 10], [0, 3, 10], [2, 10], [5, 5, 7]):
        assert (
            first_green(seen)
            == passing({minutes: right(minutes) for minutes in seen})[0][0]
        )
    assert needed(0.05) == 60


def test_the_curve_of_long_tasks() -> None:
    rng = random.Random(2)
    runs = []
    for number in range(20_000):
        minutes = 2 ** rng.uniform(0, 10)
        chance = 1 / (1 + math.exp(-(5 - math.log2(minutes))))
        runs.append(
            Run("somebody", str(number), minutes, int(rng.random() < chance), 1.0)
        )
    a, b = curve(runs)
    assert abs(a - 5) < 0.2
    assert abs(b + 1) < 0.04
    assert abs(length(runs, 0.5) - 32) < 2
    assert by_length(runs)[0] > 95 > by_length(runs)[3]


def test_drawing_tries() -> None:
    tries = [Run("somebody", "a task", 90, right, 1.0) for right in (1, 0, 0, 0)]
    assert math.isclose(one_of(tries, 1), 0.25)
    assert math.isclose(one_of(tries, 4), 1.0)


def test_the_calculation_of_the_study_finds_what_was_put_in() -> None:
    rng = random.Random(3)
    table = []
    for number in range(4000):
        helped, forecast = float(number % 2), math.exp(rng.gauss(4, 1))
        table.append(
            (
                helped,
                1.2**helped * forecast**0.8 * math.exp(rng.gauss(0, 0.5)),
                forecast,
            )
        )
    middle, low, high = effect(table)
    assert low < 0.2 < high
    assert abs(middle - 0.2) < 0.05
    assert solve([[2.0, 1.0, 5.0], [1.0, 1.0, 3.0]]) == [[2.0], [1.0]]


def test_people_who_are_called_claude_are_not_counted() -> None:
    message = """Fixed the clock.

Co-authored-by: Claude Paroz <claude@example.org>
Co-authored-by: Devin Smith <devin@example.org>
Co-authored-by: Jérémie <jeremie@company.ai>
"""
    assert named(message) == []
    assert (
        len(
            named(
                message
                + "Co-authored-by: Claude Opus 5.5 <noreply@anthropic.com>\nAssisted-by: LLM\n"
            )
        )
        == 2
    )


def test_what_the_sieves_have_held_back() -> None:
    with (HERE / "sieves" / "mistakes.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    assert all(row["held back by"] == "nobody" for row in rows if row["kind"] == "none")
    assert not any(
        row["held back by"] == "types" for row in rows if row["kind"] == "forgotten"
    )
    assert all(
        row["held back by"] == "types" for row in rows if row["kind"] == "invented"
    )
    assert (
        measured()["no sieve"]
        > measured()["types"]
        > measured()["types, happy tests"]
        > 0
    )


def hook(name: str, house: Path, file: Path) -> subprocess.CompletedProcess[str]:
    """Calls a hook in the same way as Claude Code: a wish on the standard input."""
    wish = {
        "cwd": str(house),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(file)},
    }
    return subprocess.run(
        [sys.executable, "-B", HOUSE / "claude" / "hooks" / f"{name}.py"],
        input=json.dumps(wish),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(house)},
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_nights_stay_closed(tmp_path: Path) -> None:
    assert hook("nights", tmp_path, tmp_path / "src" / "fee.py").returncode == 0
    for way in ("nights/1.txt", "src/../nights/1.txt"):
        answer = hook("nights", tmp_path, tmp_path / way)
        assert answer.returncode == 2
        assert "Only Oscar" in answer.stderr


def test_it_may_only_stop_if_everything_is_green(tmp_path: Path) -> None:
    program, test = tmp_path / "fee.py", tmp_path / "test_fee.py"
    program.write_text("def fee(minutes: int) -> int:\n    return 30 * minutes\n")
    test.write_text(
        "from fee import fee\n\n\ndef test_free() -> None:\n    assert fee(3) == 0\n"
    )
    answer = hook("finished", tmp_path, program)
    assert answer.returncode == 2
    assert "test_free" in answer.stderr
    program.write_text(
        "def fee(minutes: int) -> int:\n    return 30 * max(0, minutes - 3)\n"
    )
    assert hook("finished", tmp_path, program).returncode == 0


def test_the_settings_point_to_hooks_that_exist() -> None:
    settings = json.loads((HOUSE / "claude" / "settings.json").read_text())
    commands = [
        hook["command"]
        for groups in settings["hooks"].values()
        for group in groups
        for hook in group["hooks"]
    ]
    assert len(commands) == 2
    for command in commands:
        file = HOUSE / command.replace("${CLAUDE_PROJECT_DIR}/.claude", "claude")
        assert os.access(file, os.X_OK)


def test_the_skill_has_the_form_that_all_tools_understand() -> None:
    file = HOUSE / "claude" / "skills" / "new-door" / "SKILL.md"
    head = re.match(
        r"---\nname: ([a-z0-9-]{1,64})\ndescription: (.{1,1024})\n---\n",
        file.read_text(),
    )
    assert head
    assert head[1] == file.parent.name
