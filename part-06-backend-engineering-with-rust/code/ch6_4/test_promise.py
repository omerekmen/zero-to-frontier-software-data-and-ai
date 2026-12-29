"""The promise itself: is everything fresh, and do our guards see what they should see?"""

import copy
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from guard import limits, numbers, reasons, refusals
from houses import HERE, Json
from paper import faults, is_a

PROMISE = HERE / "promise"
PAPER: Json = json.loads((PROMISE / "openapi.json").read_text())


def test_the_python_code_comes_from_the_promise(tmp_path: Path) -> None:
    call = [
        sys.executable,
        "-m",
        "grpc_tools.protoc",
        f"-I{HERE}",
        f"--python_out={tmp_path}",
    ]
    call += [f"--pyi_out={tmp_path}", f"--grpc_python_out={tmp_path}"]
    subprocess.run([*call, "promise/lost.proto"], check=True)
    for name in ("lost_pb2.py", "lost_pb2.pyi", "lost_pb2_grpc.py"):
        assert (tmp_path / "promise" / name).read_text() == (PROMISE / name).read_text()


def changed(change: Callable[[Json], object]) -> Json:
    """The same paper with one change."""
    paper = copy.deepcopy(PAPER)
    change(paper)
    return paper


def order(paper: Json) -> Json:
    """The rules for an order."""
    rules: Json = paper["components"]["schemas"]["Order"]["properties"]
    return rules


@pytest.mark.parametrize(
    ("change", "marks"),
    [
        (lambda paper: order(paper)["ring"].update(maxLength=20), 1),
        (lambda paper: order(paper)["ring"].update(maxLength=60), 0),
        (lambda paper: order(paper)["floor"].update(minimum=0), 1),
        (lambda paper: order(paper)["floor"].update(minimum=-9), 0),
    ],
)
def test_a_limit_may_only_grow(change: Callable[[Json], object], marks: int) -> None:
    assert len(list(limits(PAPER, changed(change)))) == marks


def test_a_no_may_not_disappear() -> None:
    ours = json.loads(json.dumps(PAPER).replace('"404"', '"410"'))
    marks = [line[0] for line in refusals(PAPER, ours)]
    assert sorted(marks) == ["!", "!", "!", "?", "?", "?"]
    assert ("GET /v1/things/{thing}", "404", "nothing-here") in reasons(PAPER)


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ("  string ring = 2;", "  string bell = 2;", "+ "),
        ("  optional sint32 floor = 3;", "  optional int32 floor = 3;", "! "),
        ("  optional sint32 floor = 3;", "  sint32 floor = 3;", "! "),
        ("  optional sint32 floor = 3;", "", "! "),
        ("  optional sint32 floor = 3;", "  reserved 3;", ""),
        ("  string currency = 2;", "  string currency = 2;\n  string sign = 3;", ""),
    ],
)
def test_a_number_keeps_its_kind(tmp_path: Path, old: str, new: str, said: str) -> None:
    text = (PROMISE / "lost.proto").read_text()
    assert text.count(old) == 1
    (tmp_path / "lost.proto").write_text(text.replace(old, new))
    assert "".join(line[:2] for line in numbers(PROMISE, tmp_path)) == said


@pytest.mark.parametrize(
    ("letter", "wrong"),
    [
        ({"ring": "Costa"}, []),
        ({"ring": "Costa", "floor": 3.0}, []),
        ({"ring": "Costa", "floor": None}, []),
        ({"ring": "Costa", "floor": 3.5}, ["it.floor is no integer or null"]),
        ({"ring": "Costa", "floor": True}, ["it.floor is no integer or null"]),
        ({"ring": "", "floor": 41}, ["it.ring is too short", "it.floor is too large"]),
        ({"flor": 3}, ["it.ring is missing", "it.flor is unknown"]),
        (["Costa"], ["it is no object"]),
    ],
)
def test_we_read_the_paper_correctly(letter: object, wrong: list[str]) -> None:
    rule = {"$ref": "#/components/schemas/Order"}
    assert list(faults(PAPER, rule, letter)) == wrong


def test_true_is_no_number() -> None:
    assert is_a("integer", 3.0)
    assert not is_a("integer", True)
    assert not is_a("number", False)
