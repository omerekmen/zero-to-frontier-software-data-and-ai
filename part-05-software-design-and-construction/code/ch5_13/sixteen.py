"""Sixteen people, 246 real tasks, and a coin that decides: with an assistant, or without one.

    python3.15 sixteen.py FOLDER     (the table is loaded into this folder once)

The table is not in our repository, because it comes without a licence. It belongs to METR:
https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs, described in https://arxiv.org/abs/2507.09089
"""

import csv
import hashlib
import math
import sys
import urllib.request
from pathlib import Path
from statistics import mean

PLACE = (
    "https://raw.githubusercontent.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs/"
    "7ff2d7670235f531dff77eff58355bd77392f396/data_complete.csv"
)
KNOWN = "1493fc46dc379b15d2c39273fa7a7ee98767ff0d90dea113f300d7338f165746"


def load(folder: Path) -> list[dict[str, str]]:
    file = folder / "data_complete.csv"
    if not file.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(PLACE, timeout=60) as answer:
            file.write_bytes(answer.read())
    content = file.read_bytes()
    if hashlib.sha256(content).hexdigest() != KNOWN:
        raise ValueError(f"{file} is not the file that we know")
    return list(csv.DictReader(content.decode().splitlines()))


def solve(rows: list[list[float]]) -> list[list[float]]:
    """Gauss: turns the left side into ones and zeros. What was on the right becomes the solution."""
    rows = [row[:] for row in rows]
    for i in range(len(rows)):
        best = max(range(i, len(rows)), key=lambda k: abs(rows[k][i]))
        rows[i], rows[best] = rows[best], rows[i]
        rows[i] = [value / rows[i][i] for value in rows[i]]
        for k in range(len(rows)):
            if k != i:
                rows[k] = [
                    x - rows[k][i] * y for x, y in zip(rows[k], rows[i], strict=True)
                ]
    return [row[len(rows) :] for row in rows]


def effect(table: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    """How much longer it takes with an assistant, for the same forecast, and the 95 percent around it.

    log(time) = a + b * (1 with an assistant, 0 without) + c * log(forecast)      (chapter 12.1)
    """
    x = [(1.0, helped, math.log(forecast)) for helped, _, forecast in table]
    y = [math.log(took) for _, took, _ in table]
    square = [[sum(row[i] * row[j] for row in x) for j in range(3)] for i in range(3)]
    sides = [
        [sum(row[i] * value for row, value in zip(x, y, strict=True))] for i in range(3)
    ]
    solution = [
        row[0] for row in solve([a + b for a, b in zip(square, sides, strict=True)])
    ]
    turned = solve(
        [row + [float(i == j) for j in range(3)] for i, row in enumerate(square)]
    )
    wrong = sum(
        (value - math.sumprod(solution, row)) ** 2
        for row, value in zip(x, y, strict=True)
    )
    error = math.sqrt(wrong / (len(x) - 3) * turned[1][1])
    low, middle, high = (
        math.exp(solution[1] + step * error) - 1 for step in (-1.96, 0, 1.96)
    )
    return middle, low, high


def main(folder: Path) -> None:
    rows = load(folder)
    later = {  # the time after the review is missing for some tasks. There, we take the mean, as METR does
        helped: mean(float(r["post_review_implementation_time"]) for r in rows
                     if r["ai_treatment"] == helped and r["post_review_implementation_time"])
        for helped in ("0.0", "1.0")
    }  # fmt: skip
    table = [
        (
            float(row["ai_treatment"]),
            float(row["initial_implementation_time"])
            + float(
                row["post_review_implementation_time"] or later[row["ai_treatment"]]
            ),
            float(row["predicted_time_no_ai"]),
        )
        for row in rows
    ]
    hoped, alone = (
        sum(float(row[name]) for row in rows)
        for name in ("predicted_time_ai_allowed", "predicted_time_no_ai")
    )
    middle, low, high = effect(table)
    print(
        f"{len(rows)} tasks of {len({row['dev_id'] for row in rows})} people, {sum(helped for helped, _, _ in table):.0f} with an assistant"
    )
    print(f"what they had expected: {100 * (hoped / alone - 1):+.0f} percent")
    print(
        f"what the clock said:    {100 * middle:+.0f} percent, and probably between {100 * low:+.0f} and {100 * high:+.0f}"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
