"""A small coverage tool: which lines have run? python lines.py FOLDER TESTS PROGRAM..."""

import os
import sys
from collections.abc import Callable
from pathlib import Path
from types import CodeType

import pytest

watch = sys.monitoring


def lines_of(code: CodeType) -> set[int]:
    """All lines that could run, also those of the functions inside."""
    lines = {line for *_, line in code.co_lines() if line}
    for inside in code.co_consts:
        if isinstance(inside, CodeType):
            lines |= lines_of(inside)
    return lines


def lines_that_run(files: list[str], work: Callable[[], object]) -> dict[str, set[int]]:
    seen: dict[str, set[int]] = {file: set() for file in files}

    def note(code: CodeType, line: int) -> object:
        if code.co_filename in seen:
            seen[code.co_filename].add(line)
        return watch.DISABLE  # we want to hear of every line only once

    watch.use_tool_id(watch.COVERAGE_ID, "lines")
    watch.register_callback(watch.COVERAGE_ID, watch.events.LINE, note)
    watch.set_events(watch.COVERAGE_ID, watch.events.LINE)
    watch.restart_events()  # what an earlier call has switched off
    work()
    watch.free_tool_id(watch.COVERAGE_ID)
    return seen


def main() -> None:
    folder, tests, *names = sys.argv[1:]
    os.chdir(folder)
    sys.path.insert(0, os.getcwd())
    files = [
        str(path.resolve()) for name in names for path in sorted(Path().glob(name))
    ]
    options = ["-p", "no:cacheprovider", "-p", "no:terminal"]
    seen = lines_that_run(files, lambda: pytest.main([*options, tests]))
    every = missing = 0
    for file in files:
        lines = lines_of(compile(Path(file).read_text(), file, "exec"))
        left = sorted(lines - seen[file])
        every, missing = every + len(lines), missing + len(left)
        if left:
            print(f"  {Path(file).name}: {len(left)} lines have never run: {left}")
    print(
        f"{every - missing} of {every} lines have run: {(every - missing) / every:.0%}"
    )


if __name__ == "__main__":
    main()
