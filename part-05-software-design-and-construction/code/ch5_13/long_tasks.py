"""24,008 real runs: assistants, and tasks of which we know how long people need for them.

    python3.15 long_tasks.py FOLDER     (the file is loaded into this folder once, 15 MB)

The file is not in our repository, because it comes without a licence. It belongs to METR:
https://github.com/METR/eval-analysis-public, the runs behind "Time Horizon 1.1", state of March 5, 2026.
What we have worked out from it lies in long_tasks.csv.
"""

import csv
import hashlib
import json
import math
import sys
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from math import comb
from pathlib import Path

PLACE = (
    "https://raw.githubusercontent.com/METR/eval-analysis-public/"
    "52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-1/data/raw/runs.jsonl"
)
KNOWN = "609f904f4b6ae32129388da89d036e00bac511ad94223d2be1e58fc2b45b55cd"
BORDERS = (0, 4, 15, 60, 240, 960, math.inf)  # minutes
NAMES = (
    "under 4 minutes",
    "4 to 15 minutes",
    "15 minutes to 1 hour",
    "1 to 4 hours",
    "4 to 16 hours",
    "over 16 hours",
)
BEST = {  # the best one of its time in this list, and the month in which it came out
    "GPT-4 0314": "GPT-4, March 2023",
    "Claude 3.5 Sonnet (New) (Inspect)": "Claude 3.5 Sonnet, October 2024",
    "GPT-5 (Inspect)": "GPT-5, August 2025",
    "Claude Opus 4.6 (Inspect)": "Claude Opus 4.6, February 2026",
}


@dataclass(frozen=True)
class Run:
    who: str
    task: str
    minutes: float  # how long a person needs who knows this kind of work
    right: int  # 1 or 0, a program has checked it
    weight: float  # METR lets tasks of the same family count less


def load(folder: Path) -> list[Run]:
    """Load it once, and only read it if it is, byte by byte, the file that we know."""
    file = folder / "runs.jsonl"
    if not file.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(PLACE, timeout=120) as answer:
            file.write_bytes(answer.read())
    content = file.read_bytes()
    if hashlib.sha256(content).hexdigest() != KNOWN:
        raise ValueError(f"{file} is not the file that we know")
    rows = map(json.loads, content.decode().splitlines())
    return [
        Run(
            row["alias"],
            row["task_id"],
            row["human_minutes"],
            row["score_binarized"],
            row["invsqrt_task_weight"],
        )
        for row in rows
    ]


def tasks(runs: list[Run]) -> dict[str, list[Run]]:
    found = defaultdict(list)
    for run in runs:
        found[run.task].append(run)
    return found


def by_length(runs: list[Run]) -> list[float]:
    """Of 100 tries, how many go well? Every task counts the same, no matter how often it was tried."""
    shares = defaultdict(list)
    for tries in tasks(runs).values():
        place = sum(tries[0].minutes >= border for border in BORDERS) - 1
        shares[place].append(sum(run.right for run in tries) / len(tries))
    return [
        100 * sum(shares[place]) / len(shares[place]) for place in range(len(NAMES))
    ]


def curve(runs: list[Run]) -> tuple[float, float]:
    """A logistic curve over the doublings of the length, by Newton's method (chapters 1.9 and 12.3)."""
    a = b = 0.0
    total = sum(run.weight for run in runs)
    points = [(math.log2(run.minutes), run.right, run.weight / total) for run in runs]
    for _ in range(50):
        up = side = one = both = two = 0.0
        for x, y, weight in points:
            p = 1 / (1 + math.exp(-a - b * x))
            up += weight * (y - p)
            side += weight * (y - p) * x
            one += weight * p * (1 - p)
            both += weight * p * (1 - p) * x
            two += weight * p * (1 - p) * x * x
        area = one * two - both * both
        step, turn = (two * up - both * side) / area, (one * side - both * up) / area
        a, b = a + step, b + turn
        if abs(step) + abs(turn) < 1e-12:
            break
    return a, b


def length(runs: list[Run], share: float) -> float:
    """Tasks of this length, in minutes, go well in this share of all cases."""
    a, b = curve(runs)
    return float(2 ** ((math.log(share / (1 - share)) - a) / b))


def one_of(tries: list[Run], many: int) -> float:
    """The chance that at least one is right if we draw that many of the tries."""
    right = sum(run.right for run in tries)
    return 1 - comb(len(tries) - right, many) / comb(len(tries), many)


def main(folder: Path) -> None:
    runs = load(folder)
    everybody = defaultdict(list)
    for run in runs:
        everybody[run.who].append(run)
    print(f"{len(runs):,} runs with {len(tasks(runs))} tasks\n")
    print("Of 100 tries, so many go well:")
    print(f"{'':23}" + "".join(f"{name.split(',')[1]:>16}" for name in BEST.values()))
    table = [by_length(everybody[who]) for who in BEST]
    for place, name in enumerate(NAMES):
        print(f"{name:23}" + "".join(f"{row[place]:16.0f}" for row in table))
    print("\nTasks of this length go well")
    for who, name in BEST.items():
        half, mostly = (length(everybody[who], share) for share in (0.5, 0.8))
        print(
            f"{name:32} in half of all cases: {half:4.0f} minutes, in 80 of 100: {mostly:3.0f}"
        )

    first, *_, last = (length(everybody[who], 0.5) for who in BEST)
    months, doublings = 35, math.log2(last / first)
    print(
        f"In {months} months, this length has doubled {doublings:.1f} times, once in {months / doublings:.1f} months"
    )

    print("\nClaude Opus 4.6, and the tasks that were tried at least four times:")
    newest = tasks(everybody["Claude Opus 4.6 (Inspect)"])
    lines = []
    for name, low, high in (
        ("up to one hour", 0, 60),
        ("more than one hour", 60, math.inf),
    ):
        group = [
            tries
            for tries in newest.values()
            if low <= tries[0].minutes < high and len(tries) >= 4
        ]
        always = sum(all(run.right for run in tries) for tries in group)
        never = sum(not any(run.right for run in tries) for tries in group)
        print(
            f"{name}: {len(group)} tasks, {always} always right, {len(group) - always - never} sometimes, {never} never"
        )
        real = [
            sum(one_of(tries, many) for tries in group) / len(group)
            for many in range(1, 5)
        ]
        print(
            "   right after 1, 2, 3 and 4 tries:   "
            + "  ".join(f"{100 * share:3.0f}" for share in real)
        )
        dice = [1 - (1 - real[0]) ** many for many in range(1, 5)]
        print(
            "   if every try were a new throw:     "
            + "  ".join(f"{100 * share:3.0f}" for share in dice)
        )
        lines += [
            (name, many, round(100 * r, 1), round(100 * d, 1))
            for many, (r, d) in enumerate(zip(real, dice, strict=True), 1)
        ]

    with Path("long_tasks.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["who", *NAMES])
        writer.writerows(
            [name, *(round(share, 1) for share in row)]
            for name, row in zip(BEST.values(), table, strict=True)
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
