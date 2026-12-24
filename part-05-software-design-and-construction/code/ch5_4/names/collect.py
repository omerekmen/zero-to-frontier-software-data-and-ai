"""Collects the names of all types in three standard libraries that contain a pattern.

python3.15 names/collect.py JAVA RUST
  JAVA  a file, made with: jimage list $JAVA_HOME/lib/modules > java.txt
  RUST  a folder with the sources of the library (the component rust-src of rustup)
"""

import ast
import csv
import re
import sys
from collections.abc import Iterator
from pathlib import Path

WORDS = {
    "factory": ["Factory"],
    "visitor": ["Visitor"],
    "builder": ["Builder"],
    "iterator": ["Iterator", "Iter"],
}
NOT_THE_LIBRARY = {"test", "tests", "site-packages", "idlelib", "turtledemo"}


def java(listing: Path) -> Iterator[str]:
    """The packages java and javax, without the classes that have no name."""
    for line in listing.read_text().splitlines():
        path = line.strip()
        if path.startswith(("java/", "javax/")) and path.endswith(".class"):
            name = re.split(r"[/$]", path.removesuffix(".class"))[-1]
            if name.isidentifier():
                yield name


def python() -> Iterator[str]:
    library = Path(ast.__file__).parent
    for file in sorted(library.rglob("*.py")):
        if not NOT_THE_LIBRARY & set(file.relative_to(library).parts):
            for node in ast.walk(ast.parse(file.read_bytes())):
                if isinstance(node, ast.ClassDef):
                    yield node.name


def rust(library: Path) -> Iterator[str]:
    start = r"^\s*(?:pub(?:\([^)]*\))? )?(?:unsafe )?(?:auto )?"
    for file in sorted(library.rglob("*.rs")):
        if "tests" not in file.parts and file.name != "tests.rs":
            text = file.read_text()
            found = re.finditer(
                start + r"(?:struct|enum|trait) (\w+)", text, re.MULTILINE
            )
            yield from (match[1] for match in found)


def words_in(name: str) -> list[str]:
    """AbstractProxyFactory: Abstract, Proxy, Factory."""
    return re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+", name)


if __name__ == "__main__":
    java_list, rust_folder = Path(sys.argv[1]), Path(sys.argv[2])
    libraries = {
        "Java": list(java(java_list)),
        "Python": list(python()),
        "Rust": list(rust(rust_folder)),
    }
    with Path(__file__).with_name("found.csv").open("w", newline="") as file:
        table = csv.writer(file)
        table.writerow(["language", "types", "pattern", "name"])
        for language, names in libraries.items():
            for pattern, words in WORDS.items():
                for name in names:
                    if set(words) & set(words_in(name)):
                        table.writerow([language, len(names), pattern, name])
