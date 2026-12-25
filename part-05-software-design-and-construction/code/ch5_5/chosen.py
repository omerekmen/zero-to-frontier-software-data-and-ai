"""Which tests does a change need? python chosen.py FOLDER TESTS: notes who runs through what."""

import os
import sys
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from types import CodeType

import pytest

watch = sys.monitoring


class Footprints:
    """A listener for pytest that writes down which files every test runs through."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.visitors: dict[str, set[str]] = defaultdict(set)
        self.tests = 0
        watch.use_tool_id(watch.PROFILER_ID, "footprints")
        watch.register_callback(watch.PROFILER_ID, watch.events.PY_START, self.note)

    def note(self, code: CodeType, _: int) -> object:
        file = Path(code.co_filename)
        if file.is_relative_to(self.folder) and not file.name.startswith("test_"):
            self.visitors[str(file.relative_to(self.folder))].add(self.test)
        return watch.DISABLE  # once for every test is enough

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_call(self, item: pytest.Item) -> Iterator[None]:
        self.test, self.tests = item.nodeid, self.tests + 1
        watch.restart_events()
        watch.set_events(watch.PROFILER_ID, watch.events.PY_START)
        try:
            yield
        finally:
            watch.set_events(watch.PROFILER_ID, 0)


def main() -> None:
    folder, tests = sys.argv[1:]
    os.chdir(folder)
    sys.path.insert(0, os.getcwd())
    steps = Footprints(Path.cwd())
    options = ["-p", "no:cacheprovider", "-p", "no:terminal"]
    pytest.main([*options, tests], plugins=[steps])
    counts = {file: len(names) for file, names in steps.visitors.items()}
    for file, count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])):
        print(f"{count:5} {file}")
    average = sum(counts.values()) / len(counts)
    print(
        f"{len(counts)} files, and on average {average:.1f} of {steps.tests} tests for one of them"
    )


if __name__ == "__main__":
    main()
