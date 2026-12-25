"""Django makes a promise about its layers. Do the arrows keep it?"""

import csv
from pathlib import Path

ASKED = {
    "db": ["forms", "template", "http", "views"],  # does it know how data are shown?
    "template": ["http", "middleware", "views"],  # does it know web requests?
}


def main() -> None:
    with Path(__file__).with_name("promise.csv").open() as file:
        rows = list(csv.DictReader(file))
    for part, others in ASKED.items():
        mine = [row for row in rows if row["part"] == part]
        knows = {
            other: [row["file"] for row in mine if other in row["knows"].split()]
            for other in others
        }
        numbers = ", ".join(f"{len(files)} {other}" for other, files in knows.items())
        print(f"django/{part}: {len(mine)} files. They know: {numbers}")
        for name in sorted({name for files in knows.values() for name in files}):
            print(f"    {name}")


if __name__ == "__main__":
    main()
