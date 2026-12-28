"""What the programs of this chapter say, and what they notice."""

import subprocess
import sys
from pathlib import Path

import pytest

import aging
import clara
import drift
import exercises
import fast
import first
import honest
import logs
import table
import when
import wishes
import words
import zoom
from rides import bills, door, shelf
from why import Folder, answer

HERE = Path(__file__).parent


@pytest.fixture
def folder() -> Folder:
    return Folder(HERE / "decisions", HERE)


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """The folder with its code, to be damaged."""
    for name in ("decisions", "rides"):
        (tmp_path / name).mkdir()
        for file in (HERE / name).glob("*.*"):
            (tmp_path / name / file.name).write_bytes(file.read_bytes())
    return tmp_path


# the folder of decisions


def test_the_folder_is_in_order(folder: Folder) -> None:
    assert list(folder.check()) == []


def test_every_page_fits_on_one_page(folder: Folder) -> None:
    assert all(
        len(" ".join(page.parts.values()).split()) < 250
        for page in folder.pages.values()
    )


@pytest.mark.parametrize(
    ("words", "number"), [("cents", 2), ("GraphQL", 9), ("map house", 5), ("rust", 10)]
)
def test_the_best_page_comes_first(folder: Folder, words: str, number: int) -> None:
    assert folder.ask(words)[0].number == number


def test_all_words_have_to_be_there(folder: Folder) -> None:
    assert folder.ask("graphql dinosaur") == []
    assert answer(["dinosaur"], folder) == ["There is no page about this"]


def test_a_file_knows_its_reasons(folder: Folder) -> None:
    assert [page.number for page in folder.behind("rides/door.py")] == [7, 9]
    assert folder.named_in("rides/door.py") == {7, 9}


@pytest.mark.parametrize(
    ("file", "old", "new", "fault"),
    [
        (
            "0002-we-count-money-in-cents.md",
            "- Bad:",
            "- Good:",
            "a decision without a price",
        ),
        (
            "0002-we-count-money-in-cents.md",
            "accepted on",
            "done on",
            "what does the status",
        ),
        (
            "0002-we-count-money-in-cents.md",
            "rides/prices.py",
            "rides/costs.py",
            "there is no rides/costs.py any more",
        ),
        (
            "0005-the-map-gets-a-house-of-its-own.md",
            "- **Supersedes:** 4\n",
            "",
            "decision 5 does not say",
        ),
        (
            "0004-the-map-is-a-room-like-all-the-others.md",
            "superseded by 5",
            "accepted",
            "decision 4 does not know",
        ),
        (
            "0010-no-new-language-for-the-bills.md",
            "The bills need more than an hour",
            "",
            "",
        ),
    ],
)
def test_the_check_finds(copy: Path, file: str, old: str, new: str, fault: str) -> None:
    clara.change(copy / "decisions" / file, old, new)
    faults = "\n".join(Folder(copy / "decisions", copy).check())
    assert (fault in faults) if fault else faults == ""


def test_missing_pages_are_noticed(copy: Path) -> None:
    (copy / "decisions" / "0003-one-house-with-rooms.md").unlink()
    (copy / "decisions" / "0004-the-map-is-a-room-like-all-the-others.md").unlink()
    faults = list(Folder(copy / "decisions", copy).check())
    assert "there is no page 3, 4" in faults
    assert "page 5: decision 4 does not know that this one takes its place" in faults


def test_clara_needs_three_steps(capsys: pytest.CaptureFixture[str]) -> None:
    clara.main()
    said = capsys.readouterr().out
    assert said.count("Clara ") == 3
    assert said.endswith("everything is in order\n")


# the picture


def test_the_picture_is_true() -> None:
    assert drift.compare(drift.drawn(zoom.load()), drift.built(HERE / "rides")) == [
        "7 arrows, and the picture is true"
    ]


def test_a_stranger_has_no_questions() -> None:
    assert list(zoom.faults(zoom.load())) == []


@pytest.mark.parametrize(
    ("line", "question"),
    [
        ("Guest -> Rides/App | uses", "what for?"),
        ("Guest -> Rides/Program | writes to", "which room of Rides/Program?"),
        ("Guest -> Rides/Fax | writes to", "what is Rides/Fax?"),
        ("box  Rides/Shed | keeps old things", "what is it made of?"),
        ("person  Neighbour | looks out of the window", "nobody talks to it"),
    ],
)
def test_a_stranger_asks(line: str, question: str) -> None:
    text = (HERE / "rides.map").read_text() + line + "\n"
    assert any(question in fault for fault in zoom.faults(zoom.read(text)))


def test_what_we_see_depends_on_where_we_stand() -> None:
    assert zoom.seen("Rides/Program/door", "") == "Rides"
    assert zoom.seen("Rides/Program/door", "Rides") == "Rides/Program"
    assert zoom.seen("Rides/Program/door", "Rides/Program") == "Rides/Program/door"
    assert zoom.seen("Rides/Map", "Rides/Program") == "Rides/Map"


def test_every_picture_shows_the_same_strangers() -> None:
    everything = zoom.load()
    for inside in ("", "Rides", "Rides/Program"):
        names = {thing.name for thing in zoom.zoom(everything, inside).things}
        assert {"Bank", "Hotel program"} <= names


# the small program itself


def test_a_key_works_only_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shelf, "RIDES", [])
    monkeypatch.setattr(shelf, "KEYS", {})
    first_time = door.order("Ana", "station", "castle", "a")
    assert door.order("Ana", "station", "castle", "a") == first_time
    door.order("Ana", "castle", "airport", "b")
    page, bookmark = door.rides(limit=1)
    assert [ride.number for ride in page] == [2]
    assert [ride.number for ride in door.rides(bookmark)[0]] == [1]
    assert bills.month("Ana") == "Ana: 15.89 EUR"


# words, wishes, numbers


def test_the_middle_of_the_words() -> None:
    answers = words.read()
    assert sum(answers["likely"].values()) == 5_174
    assert [
        words.border(answers["realistic possibility"], share)
        for share in (0.05, 0.5, 0.95)
    ] == [20, 60, 85]
    assert words.far_apart({10: 1, 90: 1}) == 0.5


def test_vague_wishes_get_questions() -> None:
    found = wishes.read((HERE / "wishes.txt").read_text())
    assert [bool(wishes.questions(wish)) for wish in found] == [True] * 3 + [False] * 4


def test_the_average_hides_the_slow_ones() -> None:
    waits = fast.friday()
    assert sum(waits) / len(waits) < 300
    assert fast.of_100(waits, 99) > 800


def test_nobody_thinks_better_than_on_the_best_day() -> None:
    for mistake in (50, 500, 5_000):
        day = when.best(mistake)
        assert when.cost(day, mistake) <= min(
            when.cost(day + step, mistake) for step in (-1, -0.1, 0.1, 1)
        )
    assert when.best(5) == 0


def test_the_winner_depends_on_the_weights() -> None:
    assert table.winners((3, 3, 4)) == ["note in the app"]
    assert table.nearest_other((3, 3, 4)) == ((3, 2, 5), "SMS")
    assert len(list(table.every_way())) == 66


def test_whoever_speaks_first_counts_most() -> None:
    assert first.voices(first.share(first.speak(0.0))) == pytest.approx(7)
    shares = first.share(first.speak(0.5))
    assert shares == sorted(shares, reverse=True)
    assert sum(shares) == pytest.approx(1)
    assert first.voices(first.share(exercises.written_first(0.5))) == pytest.approx(7)


# old pictures and long logs


def test_two_pictures() -> None:
    old, new = (
        {("a", "b"), ("b", "c")},
        {("a", "b"), ("a", "c"), ("c", "a"), ("c", "b")},
    )
    assert aging.compare(old, new) == aging.Age(missing=0.75, gone=0.5)


def test_the_logs() -> None:
    pages = logs.peps()
    assert (len(pages), len(logs.rfcs())) == (749, 644)
    assert pages[416].status == "Rejected"
    assert 416 in pages[814].names


# honest pages


def test_an_honest_page() -> None:
    files = {"a.py": ["def f():", "    if x:", "        y = 1", "", "    return y"]}

    def told(text: str) -> str | None:
        return honest.where(next(honest.blocks(f"```python\n{text}\n```\n")), files)

    assert told("if x:\n    y = 1") == "a.py"
    assert told("def f():\n    # ...\n    return y") == "a.py"
    assert told("return y\n# ...\ndef f():") is None
    assert told("if x:\n    y = 2") is None
    assert "and not 'y = 1'" in honest.nearest(
        honest.Block(1, "python", ["if x:", "    y = 2"]), files
    )


@pytest.mark.parametrize("name", ["why.py", "zoom.py", "honest.py"])
def test_the_tools_start(name: str) -> None:
    words = [str(HERE / "cents/README.md"), str(HERE)] if name == "honest.py" else []
    subprocess.run(
        [sys.executable, HERE / name, *words], capture_output=True, check=True
    )
