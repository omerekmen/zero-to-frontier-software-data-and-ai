"""Two communities write down every large decision. Does anybody read it later?"""

import csv
from collections import Counter
from datetime import date
from pathlib import Path
from statistics import median
from typing import NamedTuple

LOG = Path(__file__).parent / "log"
NO = {"Rejected", "Withdrawn"}


class Pep(NamedTuple):
    number: int
    created: date
    decided: date | None
    status: str
    words: int
    not_chosen: bool  # is there a part about the ideas that were not chosen?
    names: list[int]  # which other pages does this one name?
    title: str


class Rfc(NamedTuple):
    number: int
    year: int
    words: int
    drawbacks: int  # words about what is bad about it
    alternatives: int  # words about what else would have been possible
    title: str


def peps() -> dict[int, Pep]:
    with (LOG / "peps.csv").open(newline="", encoding="utf-8") as file:
        pages = [
            Pep(
                int(row["number"]),
                date.fromisoformat(row["created"]),
                date.fromisoformat(row["decided"]) if row["decided"] else None,
                row["status"],
                int(row["words"]),
                row["not_chosen"] == "1",
                [int(number) for number in row["names"].split()],
                row["title"],
            )
            for row in csv.DictReader(file)
        ]
    return {page.number: page for page in pages}


def rfcs() -> list[Rfc]:
    with (LOG / "rfcs.csv").open(newline="", encoding="utf-8") as file:
        return [
            Rfc(
                int(row["number"]),
                int(row["year"]),
                int(row["words"]),
                int(row["drawbacks"]),
                int(row["alternatives"]),
                row["title"],
            )
            for row in csv.DictReader(file)
            if row["year"]
        ]


def later(pages: dict[int, Pep]) -> list[tuple[float, Pep, Pep]]:
    """Which page names an older one that was a no, and how many years later?"""
    return sorted(
        ((page.created - old.created).days / 365.25, old, page)
        for page in pages.values()
        for old in (pages[number] for number in page.names)
        if old.status in NO
    )


def the_no(pages: dict[int, Pep]) -> None:
    status = Counter(page.status.lower() for page in pages.values())
    most = ", ".join(f"{n} {name}" for name, n in status.most_common(4))
    print(f"Python: {len(pages)} pages, {most}")
    no = sum(page.status in NO for page in pages.values())
    named = later(pages)
    known = len({old.number for _, old, _ in named})
    print(f"  {no} are a no, and {known} of them are named by another page")
    print(f"  {sum(y > 5 for y, _, _ in named)} times, more than five years later:")
    for years, old, page in named[::-1]:
        if (old.number, page.number) in {(275, 635), (3103, 635), (416, 814)}:
            print(f"  {years:6.1f} years   PEP {old.number}, {old.title}")
            print(f"{'<- PEP ':>22}{page.number}, {page.title}")
    ends = [(page.decided, page.created) for page in pages.values() if page.decided]
    days = median((end - start).days for end, start in ends)
    print(f"  of {len(ends)} decisions, the one in the middle took {days:.0f} days")


def not_chosen(pages: dict[int, Pep]) -> None:
    print("\nwho writes about the ideas that were not chosen?")
    for first in range(2000, 2027, 3):
        years = range(first, first + 3)
        born = [page for page in pages.values() if page.created.year in years]
        told = sum(page.not_chosen for page in born)
        share = f"{told:3} of {len(born):3} PEPs {told / len(born):5.0%}"
        print(f"  {first} to {first + 2}   {share}")


def longer(accepted: list[Rfc]) -> None:
    print(f"\nRust: {len(accepted)} accepted pages, the page in the middle has")
    for years in ((2014,), (2018,), (2022, 2023), (2024, 2025, 2026)):
        some = [page for page in accepted if page.year in years]
        words = median(page.words for page in some)
        others = median(page.alternatives for page in some)
        span = f"{years[0]} to {years[-1]}" if len(years) > 1 else str(years[0])
        about = f"{words:7,.0f} words, {others:3.0f} of them about other ways"
        print(f"  {span:13}{len(some):4} pages{about}")


def main() -> None:
    pages = peps()
    the_no(pages)
    not_chosen(pages)
    longer(rfcs())


if __name__ == "__main__":
    main()
