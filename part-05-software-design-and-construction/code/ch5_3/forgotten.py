"""The tax falls from 6 to 5 percent. What happens if Lena forgets one of the pages?"""

import random
import tempfile
from pathlib import Path

from pages import drivers, month, office, receipt

RIDES = 400
MUSEUM = "museum@example.test"
OLD = {
    receipt: ("TAX_PERCENT", 6),
    month: ("VAT", 0.06),
    drivers: ("WITHOUT_TAX", 100 / 106),
    office: ("RATE", 6),
}
NEW = {
    receipt: ("TAX_PERCENT", 5),
    month: ("VAT", 0.05),
    drivers: ("WITHOUT_TAX", 100 / 105),
    office: ("RATE", 5),
}


def january(folder: Path) -> list[str]:
    """The last lines of four letters: the last receipt, museum, driver, tax office."""
    dice = random.Random(5)
    for number in range(1, RIDES + 1):
        guest = MUSEUM if number % 2 else "ana@example.test"
        kind = "airport" if dice.random() < 0.2 else "city"
        km = dice.randint(2, 15)
        receipt.finish(folder, number, guest, "ben@rides.test", kind, km)
    month.statement(folder, MUSEUM)
    drivers.earnings(folder, "ben@rides.test")
    office.tax_due(folder)
    texts = (folder / "post.txt").read_text().strip().split("\n\n")
    return [text.splitlines()[-1] for text in texts[-4:]]


def play(forgotten: object = None) -> list[str]:
    for page in OLD:
        setattr(page, *(OLD if page is forgotten else NEW)[page])
    with tempfile.TemporaryDirectory() as name:
        return january(Path(name))


if __name__ == "__main__":
    right = play()
    for place, page in enumerate(OLD):
        print(f"forgotten: {page.__name__.removeprefix('pages.')}.py")
        print(f"  it writes  {play(page)[place]}")
        print(f"  right is   {right[place]}")
