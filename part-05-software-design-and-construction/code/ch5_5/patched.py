"""Replaces a function from outside, in the wrong place and in the right one."""

import sys
from pathlib import Path
from unittest.mock import patch

from service.desk import Desk

sys.path.insert(0, str(Path(__file__).parent / "tests"))
from test_small import PaperShelf, ToyBank


def finish() -> int:
    return Desk(PaperShelf(), ToyBank()).finish(7, km=7, hour=14)


def one_cent(km: int, hour: int) -> int:
    return 1


def main() -> None:
    print(f"nothing is replaced:                {finish():3} cents")
    for place in ("service.price.price", "service.desk.price"):
        with patch(place, one_cent):
            print(f"{place + ' is replaced:':35} {finish():3} cents")


if __name__ == "__main__":
    main()
