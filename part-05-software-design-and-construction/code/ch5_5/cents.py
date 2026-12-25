"""Throws random bills at a function from chapter 5.4 that everybody has read."""

import random
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "ch5_4" / "today"))
equal_parts = import_module("strategy").equal_parts


def euros(cents: int) -> str:
    return f"{cents / 100:.2f}"


def main() -> None:
    parts = equal_parts({"ana": 400, "ben": 1800})
    print(
        f"the scene of chapter 5.4: {' + '.join(map(euros, parts))} = {euros(sum(parts))}"
    )

    dice = random.Random(5)
    wrong, missing = [], 0
    for _ in range(10_000):
        people = dice.randint(2, 8)
        eaten = {f"guest {n}": dice.randint(300, 3000) for n in range(people)}
        parts = equal_parts(eaten)
        if sum(parts) != sum(eaten.values()):
            wrong.append((sum(eaten.values()), parts))
            missing += sum(eaten.values()) - sum(parts)
    print(f"10,000 random bills, and {len(wrong):,} of them are wrong")
    bill, parts = wrong[0]
    print(f"  the first one: {euros(bill)} euros for {len(parts)} people")
    print(f"  everybody pays {euros(parts[0])}, and this makes {euros(sum(parts))}")
    print(f"  missing in all of them: {euros(missing)} euros")


if __name__ == "__main__":
    main()
