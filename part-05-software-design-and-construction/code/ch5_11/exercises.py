"""The programs behind some of the answers."""

import re
from collections import Counter
from math import log
from pathlib import Path
from statistics import fmean

import aging
import first
import logs
import table
import wishes
import zoom

HERE = Path(__file__).parent


def without_unit(text: str) -> list[str]:
    """5: the numbers of which nobody says what they count."""
    unit = r"\s*(%|percent|(milli)?seconds?|minutes?|hours?|days?|cents?|guests?|of \d)"
    numbers = re.findall(r"\b\d+\b", text)
    return [n for n in numbers if not re.search(rf"\b{n}{unit}", text)]


def how_long(wait: float, mistake: float, doubt: float, stays: float) -> float:
    """6: the day on which one more day costs as much as it saves."""
    learns = log(1 / stays)
    return max(0.0, log(mistake * doubt * learns / wait) / learns)


def never(option: tuple[int, int, int]) -> bool:
    """7: is there no way to give ten points with which this option wins?"""

    def points(weights: table.Weights) -> int:
        return sum(w * p for w, p in zip(weights, option, strict=True))

    return all(
        points(w) < max(table.total(name, w) for name in table.POINTS)
        for w in table.every_way()
    )


def rooms() -> tuple[set[str], set[str]]:
    """10: the rooms that nobody has drawn, and those that nobody has built."""
    house = "Rides/Program/"
    names = (name for name in zoom.load().things if name.startswith(house))
    on_paper = {name.removeprefix(house) for name in names}
    real = {file.stem for file in (HERE / "rides").glob("[!_]*.py")}
    return real - on_paper, on_paper - real


def written_first(moves: float, people: int = first.PEOPLE) -> list[list[float]]:
    """11: all of them write first, and only then they move towards the mean."""
    return [
        [(1 - moves) * (person == other) + moves / people for other in range(people)]
        for person in range(people)
    ]


def most_named() -> str:
    """14: which no is named by the most other pages?"""
    pages = logs.peps()
    named = Counter(number for page in pages.values() for number in page.names)
    number = max(
        (n for n in named if pages[n].status == "Rejected"), key=lambda n: named[n]
    )
    return f"PEP {number}, {pages[number].title}, named by {named[number]} others"


def one_pace(years: int) -> tuple[float, float]:
    """15: what is missing if every year is like the first, and what is really missing."""

    def missing(wait: int) -> float:
        ages = (aging.after(pictures, wait) for pictures in aging.read().values())
        return fmean(age.missing for age in ages if age)

    return 1 - (1 - missing(1)) ** years, missing(years)


def main() -> None:
    for text in ("within 5", "within 5 seconds, for 99 of 100 guests"):
        print(f"5   {text}: {without_unit(text) or 'fine'}")
    asked = wishes.questions(wishes.Wish(1, "The app must be safe.", ""))
    print(f"    about a safe app, wishes.py only asks: {asked}")
    days = how_long(wait=2, mistake=100, doubt=0.3, stays=0.7)
    print(f"6   think for {days:.1f} days")
    mail = [ways for ways in table.every_way() if table.winners(ways) == ["e-mail"]]
    print(f"7   e-mail wins with {', '.join(map(str, mail))}")
    for name, points in (("a letter", (1, 3, 5)), ("a call", (3, 2, 4))):
        print(f"    {name} {points} {'never wins' if never(points) else 'can win'}")
    print(
        "10  not drawn: {}, not built: {}".format(
            *(names or "none" for names in rooms())
        )
    )
    said = written_first(0.5)
    voices, spread = first.voices(first.share(said)), first.spread(said)
    print(
        f"11  worth {voices:.1f} people, and they seem to be {spread:.0%} as far apart"
    )
    print(f"14  {most_named()}")
    print(
        "15  after seven years, {:.0%} would be missing, and it is {:.0%}".format(
            *one_pace(7)
        )
    )


if __name__ == "__main__":
    main()
