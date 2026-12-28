"""Counts what two communities have written down about their decisions.

Usage: python3.15 log/count.py PEPS RFCS
(copies of https://github.com/python/peps and https://github.com/rust-lang/rfcs)

Python calls such a page a PEP, and keeps all of them, also the rejected ones. Rust calls
it an RFC. There, only the accepted ones come into the folder. The others stay in closed
pull requests.
"""

import csv
import re
import sys
from collections.abc import Iterator
from datetime import date, datetime
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).parent
NOT_CHOSEN = re.compile(
    r"reject|alternativ|not chosen|why not|discarded|considered"
    r"|other (ideas|options|approaches|designs)",
    re.IGNORECASE,
)
ABOUT_ITSELF = re.compile(
    r"(pep )?reject(ion|ed)( notice| notes?| of this pep)?", re.IGNORECASE
)
NAMES = re.compile(r"(?::pep:`(?:[^`<]*<)?|PEP[ -]?)0*(\d{1,4})\b")


def day(text: str) -> date | None:
    for form in ("%d-%b-%Y", "%d-%B-%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text.strip(), form).date()
        except ValueError:
            continue
    return None


def words(text: str) -> int:
    return len(re.findall(r"\w+", text))


def headings(body: str) -> Iterator[str]:
    """In a PEP, a heading is a line with a line of equal signs below."""
    lines = body.split("\n")
    for line, below in pairwise(lines):
        title, rule = line.strip(), below.strip()
        if (
            title
            and len(rule) >= max(4, len(title) - 2)
            and len(set(rule)) == 1
            and rule[0] in "=-~'^`\"*+#"
        ):
            yield title


def pep(file: Path, numbers: set[int]) -> list[object]:
    head, _, body = file.read_text(encoding="utf-8").partition("\n\n")
    lines = (line.partition(":") for line in re.sub(r"\n[ \t]+", " ", head).split("\n"))
    fields = {name.strip(): text.strip() for name, _, text in lines}
    number = int(file.stem.split("-")[1])
    created = day(fields["Created"].split(" ")[0])
    decided = re.search(r"\d{1,2}-\w{3}-\d{4}", fields.get("Resolution", ""))
    end = day(decided[0]) if decided else None
    others = any(
        NOT_CHOSEN.search(t) and not ABOUT_ITSELF.fullmatch(t) for t in headings(body)
    )
    named = sorted({int(n) for n in NAMES.findall(body)} & numbers - {number})
    title = fields["Title"]
    return [
        number,
        created,
        end or "",
        fields["Status"],
        words(body),
        int(others),
        " ".join(map(str, named)),
        title,
    ]


def section(text: str, name: str) -> int:
    """How many words does this section of an RFC have, with everything below it?"""
    found = [
        (m.start(), len(m[1]), m[2])
        for m in re.finditer(r"^(#{1,6})\s+(.+)$", text, re.MULTILINE)
    ]
    for place, (start, level, title) in enumerate(found):
        if name in title.lower():
            ends = [other for other, depth, _ in found[place + 1 :] if depth <= level]
            return words(text[start : ends[0] if ends else len(text)])
    return 0


def rfc(file: Path) -> list[object]:
    text = file.read_text(encoding="utf-8")
    started = re.search(r"Start Date:\s*[^\d\n]*(\d{4})-\d{1,2}-\d{1,2}", text)
    title = file.stem[5:].replace("-", " ")
    parts = [section(text, name) for name in ("drawback", "alternativ")]
    return [
        int(file.name[:4]),
        started[1] if started else "",
        words(text),
        *parts,
        title,
    ]


def write(name: str, head: str, rows: list[list[object]]) -> None:
    in_order = sorted(rows, key=lambda row: int(str(row[0])))
    with (HERE / name).open("w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(head.split())
        out.writerows(in_order)


def main(peps: Path, rfcs: Path) -> None:
    files = list((peps / "peps").glob("pep-*.rst"))
    numbers = {int(file.stem.split("-")[1]) for file in files}
    head = "number created decided status words not_chosen names title"
    write("peps.csv", head, [pep(file, numbers) for file in files])
    write(
        "rfcs.csv",
        "number year words drawbacks alternatives title",
        [*map(rfc, (rfcs / "text").glob("*.md"))],
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
