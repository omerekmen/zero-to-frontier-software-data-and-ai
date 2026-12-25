"""How long do the small, medium, contract and large tests take?"""

import sys
from collections import defaultdict
from pathlib import Path

import pytest


class Clock:
    def __init__(self) -> None:
        self.seconds: dict[str, float] = defaultdict(float)
        self.tests: dict[str, int] = defaultdict(int)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        kind = Path(report.nodeid.partition("::")[0]).stem.removeprefix("test_")
        self.seconds[kind] += report.duration
        self.tests[kind] += report.when == "call"


def main() -> None:
    clock = Clock()
    options = ["-p", "no:cacheprovider", "-p", "no:terminal"]
    red = pytest.main([*options, "tests"], plugins=[clock])
    if red:
        sys.exit("some tests are red")
    for kind in ("small", "medium", "contract", "large"):
        each = 1000 * clock.seconds[kind] / clock.tests[kind]
        print(f"{kind:9} {clock.tests[kind]} tests, {each:8.2f} ms for one of them")


if __name__ == "__main__":
    main()
