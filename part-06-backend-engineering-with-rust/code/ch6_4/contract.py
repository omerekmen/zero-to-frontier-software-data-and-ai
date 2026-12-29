"""Does a house keep what it has written on its paper?

For every page we invent questions around the borders of the paper: a little too long, a little too
large, of another kind, or half missing. The paper says which of them are allowed. Then we ask.

    python contract.py HOUSE ...
"""

import json
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import quote

from houses import HOTEL, Answer, House, Json, opened
from paper import METHODS, faults, follow, kinds_of

type Fault = Literal["broken", "hidden", "strange"]

STREAM = "text/event-stream"
WORDS: dict[Fault, str] = {
    "broken": "the paper says yes, and the house says no",
    "hidden": "the paper says no, and the house says yes",
    "strange": "the answer is not on the paper",
}


@dataclass(frozen=True)
class Page:
    """One thing that one can do at one address."""

    method: str
    path: str
    parameters: list[Json]
    letter: Json | None
    answers: Json


@dataclass
class Question:
    """One question, and what the paper says about it."""

    wish: str
    allowed: bool
    about: str
    letter: Any = None
    badge: str = HOTEL
    kind: str = "application/json"


@dataclass
class Report:
    """What we have found in one house: the fault, the answer, and the questions."""

    asked: int = 0
    found: dict[tuple[Fault, str], list[str]] = field(default_factory=dict)

    def count(self, fault: Fault) -> int:
        """How many questions have this fault?"""
        return sum(
            len(asked) for (kind, _), asked in self.found.items() if kind == fault
        )


def pages(paper: Json) -> Iterator[Page]:
    """Everything that one can do."""
    for path, item in paper["paths"].items():
        for method in METHODS & item.keys():
            page = item[method]
            both = item.get("parameters", []) + page.get("parameters", [])
            letter = follow(paper, page.get("requestBody", {})).get("content", {})
            yield Page(
                method.upper(),
                path,
                [follow(paper, one) for one in both],
                next((kind["schema"] for kind in letter.values()), None),
                page["responses"],
            )


def tries(paper: Json, schema: Json) -> Iterator[Any]:
    """Values on both sides of every border, and one of every other kind."""
    yield from (None, True, 0, 3.0, 3.5, "", "3", "a", " ", "é", "x" * 300, [], {})
    for kind in kinds_of(paper, schema):
        edges = [kind[edge] for edge in ("minimum", "maximum") if edge in kind]
        yield from (edge + step for edge in edges for step in (-1, 0, 1))
        edges = [kind[edge] for edge in ("minLength", "maxLength") if edge in kind]
        yield from ("x" * (edge + step) for edge in edges for step in (-1, 0, 1))
        for word in kind.get("enum", []):
            yield from (word, word.upper())


def good(paper: Json, schema: Json) -> Any:
    """The shortest letter that the paper allows."""
    schema = follow(paper, schema)
    if "properties" in schema:
        must = schema.get("required", [])
        return {name: good(paper, schema["properties"][name]) for name in must}
    allowed = (
        value for value in ("Reception", 3) if not any(faults(paper, schema, value))
    )
    return next(allowed, None)


def in_an_address(value: Any) -> str | None:
    """In an address, everything is a text. Nobody has a rule for halves and lists."""
    return str(value) if isinstance(value, str | int) and value is not True else None


def as_the_paper_sees_it(paper: Json, schema: Json, text: str) -> Any:
    """If a number should stand there, the paper sees a number."""
    kinds = [kind.get("type", []) for kind in kinds_of(paper, schema)]
    whole = any("integer" in kind for kind in kinds)
    return int(text) if whole and re.fullmatch(r"0|-?[1-9]\d*", text) else text


def questions(paper: Json, page: Page, thing: str) -> Iterator[Question]:
    """Good ones and bad ones."""
    wish = f"{page.method} {page.path.replace('{thing}', thing)}"
    letter: Any = good(paper, page.letter) if page.letter else None
    yield Question(wish, True, "a good question", letter)
    yield Question(wish, True, "nobody has a badge", letter, badge="")
    yield Question(
        wish, True, "a badge that nobody knows", letter, badge="hotel-castle"
    )
    if "{thing}" in page.path:
        for other in ("3", "99", "0", "05", "+5", "5.0", "five", "%C3%A9", "9" * 30):
            address = page.path.replace("{thing}", other)
            yield Question(f"{page.method} {address}", True, "another thing", letter)
    for one in page.parameters:
        if one["in"] == "query":
            yield from addresses(paper, wish, one)
    if page.letter:
        yield from letters(paper, page.letter, wish, letter)


def addresses(paper: Json, wish: str, one: Json) -> Iterator[Question]:
    """What stands behind the question mark."""
    name, schema = one["name"], one.get("schema", {})
    if any(kind.get("format") == "ours" for kind in kinds_of(paper, schema)):
        return  # nobody can invent such a text
    for text in dict.fromkeys(filter(None, map(in_an_address, tries(paper, schema)))):
        seen = as_the_paper_sees_it(paper, schema, text)
        allowed = not any(faults(paper, schema, seen))
        yield Question(f"{wish}?{name}={quote(text)}", allowed, f"{name}={text[:12]}")


def letters(paper: Json, schema: Json, wish: str, letter: Json) -> Iterator[Question]:
    """What stands in the letter."""
    fields = follow(paper, schema)["properties"]
    changed: list[tuple[str, Any]] = [
        (f"{name}: {json.dumps(value)[:14]}", {**letter, name: value})
        for name, shape in fields.items()
        for value in tries(paper, shape)
    ]
    changed += [
        (f"without {name}", {key: x for key, x in letter.items() if key != name})
        for name in fields
    ]
    changed += [("colour: red", {**letter, "colour": "red"}), ("a list", [letter])]
    for about, value in changed:
        yield Question(wish, not any(faults(paper, schema, value)), about, value)
    yield Question(wish, False, "half a letter", b'{"ring": "Rec')
    yield Question(wish, False, "no letter", b"")
    yield Question(wish, False, "a text", letter, kind="text/plain")


def fits(paper: Json, shape: Json, answer: Answer) -> bool:
    """Is this letter as it is drawn on the paper?"""
    try:
        return not any(faults(paper, shape, answer.json()))
    except ValueError:  # it says that it is JSON, and it is not
        return False


def compare(
    paper: Json, page: Page, question: Question, answer: Answer
) -> Iterator[Fault]:
    """Is this answer on the paper, and is it the right one?"""
    if answer.status >= 500:
        yield "strange"
        return
    known = page.answers.get(str(answer.status))
    known = follow(paper, known) if known else {}
    shape = known.get("content", {}).get(answer.kind)
    if (
        shape is None
        or answer.kind != STREAM
        and not fits(paper, shape["schema"], answer)
    ):
        yield "strange"
    if question.allowed and answer.status in (400, 413, 415, 422):
        yield "broken"
    if not question.allowed and answer.status < 400:
        yield "hidden"


def look(house: House) -> Report:
    """Ask everything that one can ask, and compare it with the paper."""
    paper = house.ask("GET /v1/openapi.json").json()
    report = Report()
    for page in sorted(pages(paper), key=lambda page: (page.path, page.method)):
        for question in questions(paper, page, "5"):
            with house.line(
                question.wish,
                question.letter,
                question.badge,
                **({"Content_Type": question.kind} if page.letter else {}),
            ) as line:
                kind = (line.headers.get("content-type") or "").partition(";")[0]
                letter = b"" if kind == STREAM else line.read()  # a stream never ends
                answer = Answer(line.status, kind, letter)
            report.asked += 1
            for fault in compare(paper, page, question, answer):
                asked = report.found.setdefault(
                    (fault, f"{answer.status} {answer.kind}"), []
                )
                asked.append(f"{page.method} {page.path}, {question.about}")
    return report


def main() -> None:
    for name in sys.argv[1:] or ["rust", "utoipa"]:
        with opened(name, bank=5) as house:
            report = look(house)
        print(f"{name}: {report.asked} questions")
        for fault, words in WORDS.items():
            print(f"  {report.count(fault):4}  {words}")
            for (kind, answer), asked in sorted(report.found.items()):
                if kind == fault:
                    print(f"        {len(asked):4} x {answer}, such as {asked[0]}")


if __name__ == "__main__":
    main()
