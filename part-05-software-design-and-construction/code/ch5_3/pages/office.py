"""Once a month: how much tax do we owe?"""

from pathlib import Path

RATE = 6
TAX_OFFICE = "tax@state.test"


def tax_due(folder: Path) -> None:
    total = 0
    for line in (folder / "rides.txt").read_text().splitlines():
        total += int(line.split(",")[3])
    due = total - round(total * 100 / (100 + RATE))
    text = f"Tax of this month: {due / 100:.2f} euros."
    with (folder / "post.txt").open("a") as post:
        print(f"To: {TAX_OFFICE}\n{text}\n", file=post)
