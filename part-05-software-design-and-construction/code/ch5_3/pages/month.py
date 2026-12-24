"""On the last day of the month: one statement for all rides of a customer."""

from pathlib import Path

VAT = 0.06


def statement(folder: Path, customer: str) -> None:
    lines = []
    total = 0
    for line in (folder / "rides.txt").read_text().splitlines():
        number, guest, _, price = line.split(",")
        if guest == customer:
            lines.append(f"ride {number}: {int(price) / 100:.2f}")
            total += int(price)
    tax = total - round(total / (1 + VAT))
    lines.append(f"Together: {total / 100:.2f} euros, {tax / 100:.2f} of it tax.")
    text = "\n".join(lines)
    with (folder / "post.txt").open("a") as post:
        print(f"To: {customer}\n{text}\n", file=post)
