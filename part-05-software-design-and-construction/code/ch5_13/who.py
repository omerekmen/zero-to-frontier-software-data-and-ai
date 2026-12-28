"""Ten large programs: how many of their changes say that an assistant has helped?

The two tables in history/ come from history/measure.py, which has read the messages of all commits.
"""

import csv
from pathlib import Path

HISTORY = Path(__file__).parent / "history"
AUTUMN = ("2026-09", "2026-10", "2026-11")


def table(name: str) -> list[dict[str, str]]:
    with (HISTORY / name).open(newline="") as file:
        return list(csv.DictReader(file))


def main() -> None:
    months = table("who.csv")
    print("              changes      say so, of 100    how many    of these, from")
    print("           since 2025    in autumn 2026      people    a single person")
    for row in table("programs.csv"):
        autumn = [
            m for m in months if m["program"] == row["program"] and m["month"] in AUTUMN
        ]
        share = (
            100
            * sum(int(m["named"]) for m in autumn)
            / sum(int(m["changes"]) for m in autumn)
        )
        alone = 100 * int(row["largest"]) / max(1, int(row["named"]))
        last = f"{alone:12.0f} of 100" if int(row["named"]) else f"{'-':>12}"
        print(
            f"{row['program']:12}{int(row['changes']):9,}{share:18.1f}{int(row['people']):12}{last}"
        )

    print("\npandas          all changes    say so      Linux    all changes    say so")
    year = [m for m in months if m["month"] >= "2026-01"]
    pandas, linux = (
        [m for m in year if m["program"] == name] for name in ("pandas", "linux")
    )
    for one, two in zip(pandas, linux, strict=True):
        print(
            f"{one['month']:12}{int(one['changes']):12}{int(one['named']):10}",
            end="      ",
        )
        print(f"{two['month']:9}{int(two['changes']):11,}{int(two['named']):10,}")
    before = [
        int(m["changes"])
        for m in months
        if m["program"] == "pandas" and m["month"] < "2026-01"
    ]
    print(f"pandas in 2025: {sum(before) / len(before):.0f} changes a month")
    rest = [int(m["changes"]) - int(m["named"]) for m in pandas if m["month"] in AUTUMN]
    print(
        f"pandas in autumn 2026, without those that name an assistant: {sum(rest) / 3:.0f} a month"
    )


if __name__ == "__main__":
    main()
