"""How often does pytest ring its bells, and who is listening?"""

import ast
import contextlib
import io
import os
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from _pytest import hookspec


class Ear:
    """A plugin that only counts. It hears every bell from the start of the session."""

    def __init__(self) -> None:
        self.rings: Counter[str] = Counter()
        self.answers: Counter[str] = Counter()
        self.plugins = 0

    def pytest_configure(self, config: pytest.Config) -> None:
        manager = config.pluginmanager
        self.plugins = len([plugin for plugin in manager.get_plugins() if plugin])
        manager.add_hookcall_monitoring(self.before, lambda *_: None)

    def before(
        self, name: str, listeners: Sequence[object], _: Mapping[str, object]
    ) -> None:
        self.rings[name] += 1
        self.answers[name] += len(listeners)


def bells() -> list[str]:
    """The names of all bells, from the file in which pytest lists them."""
    tree = ast.parse(Path(hookspec.__file__).read_text())
    return [
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("pytest_")
    ]


def listen(tests: int) -> Ear:
    """Runs so many tests that do nothing, in a folder with nothing else in it."""
    ear = Ear()
    quiet = contextlib.redirect_stdout(io.StringIO())
    with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder), quiet:
        file = Path(f"test_{tests}.py")
        file.write_text("".join(f"def test_{n}(): pass\n" for n in range(tests)))
        options = ["--rootdir=.", "-p", "no:cacheprovider"]
        pytest.main([str(file), *options], plugins=[ear])
    return ear


if __name__ == "__main__":
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"  # only what pytest brings itself
    print(f"pytest {pytest.__version__} has {len(bells())} bells")
    one, many = listen(1), listen(101)
    print(f"plugins at the start: {one.plugins}, and one of them is ours")
    print(f"one empty test:       {one.rings.total()} rings")
    print(f"101 empty tests:      {many.rings.total()} rings")
    more = many.rings - one.rings
    print(f"for every further test: {more.total() / 100:g} rings")
    for name, rings in more.most_common():
        print(f"  {name:28} {rings / 100:g}")
    listeners = sum((many.answers - one.answers).values()) / 100
    print(f"and {listeners:g} listeners are called")
