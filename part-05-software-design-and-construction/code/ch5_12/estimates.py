"""8,252 real tasks of a real company: what was said, and how long it took.

python3.15 estimates.py FOLDER     (the two tables are loaded into this folder once)

The tables are not in our repository, because their licence does not allow changed copies.
SiP Task Effort Estimation, 2019, Dr Stephen Cullum / Software in Partnership Limited.
Licensed under CC BY-NC-ND 4.0. https://github.com/Derek-Jones/SiP_dataset
"""

import csv
import hashlib
import sys
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from statistics import median

from friday import play

PLACE = (
    "https://raw.githubusercontent.com/Derek-Jones/SiP_dataset/"
    "fed32c65e974bdcabd417c695508fed05f93c215/"
)
TABLES = {
    "Sip-task-info.csv": "28621aa8b0ce05c270085a78e96a4d37f1bb39c1a5d260059ff3c197de961a4a",
    "est-act-dates.csv": "4d5a5ea633969dd782ab3d6b2b0c6cf2fcc65d9bb1c22f332ac7d9abf5ead1e9",
}
BORDERS = (0.25, 0.5, 0.999, 1.001, 1.5, 2.001, 4.001)
NAMES = ("less than a quarter", "a quarter to a half", "a half to the whole",
         "exactly as said", "up to one and a half", "up to twice",
         "up to four times", "even more")  # fmt: skip


@dataclass(frozen=True)
class Task:
    number: int
    person: str
    said: float  # hours
    took: float  # hours
    first_day: date | None  # the day of the estimate
    last_day: date | None


def table(folder: Path, name: str) -> list[dict[str, str]]:
    """Load it once, and only read it if it is, byte by byte, the file that we know."""
    file = folder / name
    if not file.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(PLACE + name, timeout=60) as answer:
            file.write_bytes(answer.read())
    content = file.read_bytes()
    if hashlib.sha256(content).hexdigest() != TABLES[name]:
        raise ValueError(f"{name} is not the file that we know")
    rows = list(csv.DictReader(content.decode("latin-1").splitlines()))
    return sorted(rows, key=lambda row: int(row["TaskNumber"]))


def day(text: str) -> date | None:
    if text in ("", "NA"):
        return None
    return datetime.strptime(text, "%d-%b-%y").date()


def tasks(folder: Path) -> list[Task]:
    """Every finished task once, chosen as in the paper of Jones and Cullum."""
    found: dict[int, Task] = {}
    pairs = zip(*(table(folder, name) for name in TABLES), strict=True)
    for row, days in pairs:
        number = int(row["TaskNumber"])
        open_ = row["StatusCode"] in ("CANCELLED", "TEMPLATE", "CHRONICLE")
        if not open_ and number not in found:
            found[number] = Task(
                number,
                row["DeveloperID"],
                float(row["HoursEstimate"]),
                float(row["HoursActual"]),
                day(days["EstimateOn"]),
                day(days["CompletedOn"]),
            )
    return list(found.values())


def shares(all_tasks: list[Task]) -> list[float]:
    """Which part of the tasks lies between two borders?"""
    counts = [0] * len(NAMES)
    for task in all_tasks:
        counts[sum(task.took / task.said > border for border in BORDERS)] += 1
    return [count / len(all_tasks) for count in counts]


def try_the_dice(
    all_tasks: list[Task], back: int = 25, steps: int = 5
) -> tuple[int, dict[str, float]]:
    """How often is the promise kept, if it comes from somebody's own past?"""
    people: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for task in all_tasks:
        people[task.person].append((task.said, task.took))
    kept = {"the sum of the estimates": 0, "50%": 0, "80%": 0, "90%": 0}
    number = 0
    for past in people.values():
        for start in range(back, len(past) - steps + 1, steps):
            job = past[start : start + steps]
            futures = play([s for s, _ in job], past[start - back : start], 500)
            took = sum(t for _, t in job)
            number += 1
            kept["the sum of the estimates"] += took <= sum(s for s, _ in job)
            for name in ("50%", "80%", "90%"):
                kept[name] += took <= futures[int(int(name[:-1]) / 100 * 500)]
    return number, {name: count / number for name, count in kept.items()}


def little(all_tasks: list[Task]) -> tuple[float, float, float]:
    """New tasks in a day, days for one task, and open tasks, counted day by day."""
    spans = [
        (t.first_day.toordinal(), t.last_day.toordinal())
        for t in all_tasks
        if t.first_day and t.last_day and t.first_day <= t.last_day
    ]
    start = min(first for first, _ in spans)
    is_open = [0] * (max(last for _, last in spans) - start)
    for first, last in spans:
        for number in range(first - start, last - start):
            is_open[number] += 1
    each = sum(last - first for first, last in spans) / len(spans)
    return len(spans) / len(is_open), each, sum(is_open) / len(is_open)


def main() -> None:
    found = tasks(Path(sys.argv[1]))
    said, took = sum(t.said for t in found), sum(t.took for t in found)
    print(f"{len(found):,} tasks: {said:,.0f} hours were said, and {took:,.0f} needed")
    for name, share in zip(NAMES, shares(found), strict=True):
        print(f"  {name:22}{share:5.0%}")

    print(
        "\nhours of work      tasks   on the same day   half within   80 of 100 within"
    )
    for low, high in ((0, 1), (1, 3.5), (3.5, 7), (7, 14), (14, 35)):
        waits = sorted(
            (t.last_day - t.first_day).days
            for t in found
            if low < t.took <= high
            and (t.first_day and t.last_day and t.first_day <= t.last_day)
        )
        at_once = sum(days == 0 for days in waits) / len(waits)
        later = waits[int(0.8 * len(waits))]
        print(
            f"{low:4} to {high:4}{len(waits):14,}{at_once:18.0%}"
            f"{median(waits):9g} days{later:14} days"
        )

    new, each, counted = little(found)
    print(f"\n{new:.2f} new tasks a day, and each is open for {each:.1f} days:")
    print(
        f"{new:.2f} x {each:.1f} = {new * each:.1f}. Counted day by day: {counted:.1f}"
    )

    number, kept = try_the_dice(found)
    print(f"\nfive tasks, {number:,} times: was it enough?")
    for name, share in kept.items():
        print(f"  {name:26}{share:4.0%}")


if __name__ == "__main__":
    main()
