"""The dance of `vouch.py` with a thief. We try every order in which things can happen.

python3.15 scenes.py                   who gets in?
python3.15 scenes.py late riddle       how he gets in, if the two houses only have the riddle
python3.15 scenes.py enough            the smallest sets that are enough (one minute)

There are two bad ends: he is in as Marta, or Marta is in as him (then she writes her notes into
his account, and does not notice it)."""

import sys
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from contextlib import suppress
from copy import deepcopy
from dataclasses import dataclass, field
from itertools import combinations

import vouch
from passkey import No
from vouch import ALL, BACK, Desk, Form, Office, address, form

HIS_HOUSE = f"{vouch.DESK}.evil.example/back"  # it begins like our address
HE_IS_HER, SHE_IS_HIM = "he is in as Marta", "Marta is in as him"
ENDS = {"he": HE_IS_HER, "she": SHE_IS_HIM}
THIEVES = {
    "links": "he can only send links to Marta",
    "late": "he can also read old addresses, in a log",
    "quick": "he reads every address, and he is quicker than she is",
}


class QuietOffice(Office):
    """Without seals. They are not our subject here, and they need time."""

    def __post_init__(self) -> None:
        pass

    def letter(self, person: str, nonce: str) -> str:
        return f"{person} {nonce}"


class QuietDesk(Desk):
    def read(self, letter: str) -> Form:
        return dict(zip(("sub", "nonce"), letter.split(" "), strict=True))


class Words:
    """New words, but always the same ones: so we can play a scene again."""

    def __init__(self) -> None:
        self.count = 0

    def __call__(self) -> str:
        self.count += 1
        return f"word-{self.count}"


@dataclass
class World:
    desk: Desk
    thief: str
    questions: list[str] = field(default_factory=list)  # the thief knows these
    codes: list[str] = field(default_factory=list)  # and these
    states: list[str] = field(default_factory=list)  # and these
    hers: list[str] = field(
        default_factory=list
    )  # answers that wait in Marta's browser
    done: set[str] = field(default_factory=set)
    story: list[str] = field(default_factory=list)

    def knows(self, answer: str) -> None:
        self.codes.append(form(answer)["code"])
        self.states.append(form(answer)["state"])

    def comes_to_her(self, answer: str) -> None:
        """The office has sent Marta's browser on. Where to?"""
        if answer.startswith(HIS_HOUSE):
            self.knows(answer)
            return
        self.hers.append(answer)
        if self.thief == "quick":
            self.knows(answer)


type Move = Callable[[World], object]


def answers_himself(question: str) -> Move:
    return lambda w: w.knows(w.desk.office.visit("thief", question))


def opens(link: str) -> Move:
    """Marta opens a link that somebody has sent her. She has not wanted to come in."""
    return lambda w: w.comes_to_her(w.desk.office.visit("marta", link, wanted=False))


def comes_back(browser: str, answer: str) -> Move:
    return lambda w: w.desk.back(browser, answer)


def her_browser_brings(answer: str) -> Move:
    def brings(w: World) -> None:
        w.hers.remove(answer)
        if w.thief == "late":
            w.knows(answer)
        w.desk.back("hers", answer)

    return brings


def moves(world: World) -> Iterator[tuple[str, Move]]:
    """Everything that somebody can do now. Everybody asks at most once."""
    once: dict[str, Move] = {
        "Marta wants to come in, and the office answers": lambda w: w.comes_to_her(
            w.desk.office.visit("marta", w.desk.begin("hers"))
        ),
        "he wants to come in, and keeps the question": lambda w: w.questions.append(
            w.desk.begin("his")
        ),
    }
    for question in world.questions:
        once["he answers this question himself"] = answers_himself(question)
        once["Marta opens a link with his question"] = opens(question)
        changed = form(question) | {"redirect_uri": HIS_HOUSE}
        words = (
            "Marta opens a link with his question, and with the address of his house"
        )
        once[words] = opens(address(f"{vouch.OFFICE}/authorize", changed))
    for words, move in once.items():
        if words not in world.done:
            yield words, move
    for answer in world.hers:
        yield "her browser brings the answer to the desk", her_browser_brings(answer)
    for code in world.codes:
        whose = world.desk.office.tickets[code].person
        of = "Marta" if whose == "marta" else "his own"
        for state in dict.fromkeys(
            world.states + [form(q)["state"] for q in world.questions]
        ):
            brought = address(BACK, {"code": code, "state": state})
            yield f"he brings a code to the desk: {of}", comes_back("his", brought)
            yield (
                f"Marta opens a link to the desk with a code: {of}",
                comes_back("hers", brought),
            )


def bad(world: World) -> set[str]:
    inside = world.desk.inside
    ends = {HE_IS_HER} if inside.get("his") == "marta" else set()
    return ends | ({SHE_IS_HIM} if inside.get("hers") == "thief" else set())


def play(careful: Iterable[str], thief: str) -> dict[str, list[str]]:
    """All scenes, the shorter ones first. For each bad end, we keep the first story."""
    careful = frozenset(careful)
    words = Words()
    desk = QuietDesk(QuietOffice(careful, words), careful, words)
    found: dict[str, list[str]] = {}
    waiting = deque([World(desk, thief)])
    while waiting and len(found) < 2:
        world = waiting.popleft()
        for name, move in moves(world):
            new = deepcopy(world)
            new.done.add(name)
            new.story.append(name)
            with suppress(No):
                move(new)
            # Even if somebody has said no: what the thief has read, he has read.
            for end in bad(new):
                found.setdefault(end, new.story)
            if len(new.story) < 6:
                waiting.append(new)
    return found


def enough(thief: str) -> Iterator[str]:
    """The smallest sets with which this thief reaches nothing."""
    small: list[set[str]] = []
    for size in range(len(ALL) + 1):
        for some in map(set, combinations(sorted(ALL), size)):
            if not any(less <= some for less in small) and not play(some, thief):
                small.append(some)
                yield " + ".join(sorted(some))


ROWS = """nothing
state
riddle
riddle + exact
riddle + exact + once
riddle + exact + once + state
riddle + asked
riddle + exact + once + state + nonce + asked"""


def main() -> None:
    print(
        f"{'the two houses have':48}"
        + "".join(f"{thief:<12}" for thief in THIEVES).rstrip()
    )
    for row in ROWS.splitlines():
        marks = []
        for thief in THIEVES:
            found = play(ALL.intersection(row.split(" + ")), thief)
            marks.append(
                " ".join(word for word, end in ENDS.items() if end in found) or "-"
            )
        print(f"{row:48}" + "".join(f"{mark:<12}" for mark in marks).rstrip())
    print()
    for word, meaning in (ENDS | THIEVES).items():
        print(f"    {word:8}{meaning}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case []:
            main()
        case ["enough"]:
            for thief, words in THIEVES.items():
                print(f"{thief} ({words}):", *enough(thief), sep="\n    ")
        case [thief, *careful]:
            for end, story in play(careful, thief).items():
                print(f"{end}:")
                print("".join(f"    {step}\n" for step in story))
