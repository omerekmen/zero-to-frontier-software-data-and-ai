"""In the evening: what has a driver earned?"""

from pathlib import Path

WITHOUT_TAX = 100 / 106
DRIVERS_SHARE = 0.8


def earnings(folder: Path, name: str) -> None:
    total = 0
    for line in (folder / "rides.txt").read_text().splitlines():
        _, _, driver, price = line.split(",")
        if driver == name:
            total += int(price)
    share = round(round(total * WITHOUT_TAX) * DRIVERS_SHARE)
    text = f"Your share: {share / 100:.2f} euros."
    with (folder / "post.txt").open("a") as post:
        print(f"To: {name}\n{text}\n", file=post)
