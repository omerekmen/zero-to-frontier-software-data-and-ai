"""Asks the folder of decisions, so that nobody has to ask Oscar.

python3.15 why.py                        all decisions, one line for each
python3.15 why.py graphql                the pages about this, the best one first
python3.15 why.py --code rides/maps.py   why is this file as it is?
python3.15 why.py --check                is the folder in order?
"""

import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

PARTS = ("Context", "Decision", "Not chosen", "Consequences", "Look again when")
STATUS = re.compile(
    r"(proposed|accepted|rejected|superseded by \d+) on \d{4}-\d{2}-\d{2}(, .+)?"
)


@dataclass(frozen=True)
class Page:
    """One decision, as it stands in its file."""

    file: str
    number: int
    title: str
    facts: dict[str, str]  # Status, Who, Code, Supersedes
    parts: dict[str, str]  # Context, Decision, ...

    @property
    def status(self) -> str:
        return self.facts.get("Status", "")

    @property
    def later(self) -> int | None:
        """The number of the page that has taken the place of this one."""
        found = re.match(r"superseded by (\d+)", self.status)
        return int(found[1]) if found else None

    @property
    def older(self) -> int | None:
        return int(self.facts.get("Supersedes", 0)) or None

    @property
    def code(self) -> list[str]:
        return re.findall(r"[\w./-]+", self.facts.get("Code", ""))

    def short(self) -> str:
        return " ".join(self.parts.get("Decision", "").split())


def read(file: Path) -> Page:
    head, *rest = file.read_text(encoding="utf-8").split("\n## ")
    number, title = re.match(r"# (\d+)\. (.+)", head).groups()  # type: ignore[union-attr]
    facts = dict(re.findall(r"^- \*\*(.+?):\*\* (.+)$", head, re.MULTILINE))
    parts = {
        name: text.strip() for name, _, text in (part.partition("\n") for part in rest)
    }
    return Page(file.name, int(number), title, facts, parts)


class Folder:
    def __init__(self, folder: Path, code: Path) -> None:
        self.code = code
        self.pages = {
            page.number: page for page in map(read, sorted(folder.glob("[0-9]*.md")))
        }

    def ask(self, words: str) -> list[Page]:
        """The pages with all of these words. A word in the title counts ten times."""
        wanted = words.lower().split()

        def points(page: Page) -> int:
            text = " ".join(page.parts.values()).lower()
            found = [10 * page.title.lower().count(w) + text.count(w) for w in wanted]
            return sum(found) if all(found) else 0

        return sorted(
            (p for p in self.pages.values() if points(p)), key=points, reverse=True
        )

    def behind(self, file: str) -> list[Page]:
        return [page for page in self.pages.values() if file in page.code]

    def named_in(self, file: str) -> set[int]:
        """The numbers behind the words `decision` and `decisions` in this file."""
        said = re.findall(
            r"decisions? (\d+(?:(?:, | and )\d+)*)", (self.code / file).read_text()
        )
        return {
            int(number) for numbers in said for number in re.findall(r"\d+", numbers)
        }

    def check(self) -> Iterator[str]:
        for page in self.pages.values():
            yield from (f"page {page.number}: {fault}" for fault in self.faults(page))
        if missing := set(range(1, max(self.pages) + 1)) - set(self.pages):
            yield f"there is no page {', '.join(map(str, sorted(missing)))}"
        for path in sorted((self.code / "rides").glob("*.py")):
            file = str(path.relative_to(self.code))
            for number in sorted(self.named_in(file)):
                named = self.pages.get(number)
                if named is None or file not in named.code:
                    yield f"{file} names decision {number}, and this page does not know it"
                elif named.later:
                    yield f"{file} names decision {number}, but now, {named.later} counts"

    def faults(self, page: Page) -> Iterator[str]:
        if not page.file.startswith(f"{page.number:04}-"):
            yield f"the file is called {page.file}"
        if not STATUS.fullmatch(page.status):
            yield f"what does the status {page.status!r} mean?"
        if empty := [name for name in PARTS if not page.parts.get(name)]:
            yield f"nothing is written under {', '.join(empty)}"
        if "- Bad:" not in page.parts.get("Consequences", ""):
            yield "a decision without a price"
        yield from self.neighbours(page)
        for file in () if page.later else page.code:
            if not (self.code / file).exists():
                yield f"there is no {file} any more"
            elif page.number not in self.named_in(file):
                yield f"{file} does not say that there is a reason"

    def neighbours(self, page: Page) -> Iterator[str]:
        """The old page names the new one, and the new page names the old one."""
        later = self.pages.get(page.later or 0)
        if page.later and (not later or later.older != page.number):
            yield f"decision {page.later} does not say that it takes its place"
        older = self.pages.get(page.older or 0)
        if page.older and (not older or older.later != page.number):
            yield f"decision {page.older} does not know that this one takes its place"


def show(pages: list[Page]) -> list[str]:
    return [
        f"{p.number:3}. {p.title}\n     {p.status}\n     {p.short()}\n" for p in pages
    ]


def answer(words: list[str], folder: Folder) -> list[str]:
    match words:
        case []:
            pages = folder.pages.values()
            return [
                f"{p.number:3}. {p.title:45}{p.status.partition(',')[0]}" for p in pages
            ]
        case ["--check"]:
            return list(folder.check()) or [
                f"{len(folder.pages)} pages, and everything is in order"
            ]
        case ["--code", file]:
            return show(folder.behind(file)) or [
                "Nobody has written anything about this file"
            ]
        case _:
            return show(folder.ask(" ".join(words))) or ["There is no page about this"]


def main(words: list[str], here: Path = Path(__file__).parent) -> None:
    print(*answer(words, Folder(here / "decisions", here)), sep="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
