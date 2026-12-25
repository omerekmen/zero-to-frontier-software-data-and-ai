"""In March 2026, GitHub has changed 26 things of its door that it could not change before.
The words and the reasons in regrets.csv are ours. Which of them has our guard found?"""

import csv
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    found = (HERE / "real" / "found.txt").read_text()
    with (HERE / "regrets.csv").open() as file:
        rows = list(csv.DictReader(file))
    why = Counter(row["why"] for row in rows)
    seen = Counter(row["why"] for row in rows if re.search(row["look_for"], found))
    print(f"{len(rows)} changes, and the guard has found {seen.total()}")
    for reason, number in why.most_common():
        print(f"  {reason:28}{number:3}  found {seen[reason]}")


if __name__ == "__main__":
    main()
