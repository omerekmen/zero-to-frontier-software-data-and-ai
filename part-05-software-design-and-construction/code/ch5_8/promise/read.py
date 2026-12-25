"""Which parts of Django does a file know? Only the files of two parts: db and template."""

import ast
import csv
import sys
from collections.abc import Iterator
from zipfile import ZipFile


def known(text: bytes, folder: list[str]) -> Iterator[str]:
    """All names that this file imports, with dots: django.http, django.db.models ..."""
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            yield from (name.name for name in node.names)
        elif isinstance(node, ast.ImportFrom):
            start = folder[: len(folder) - node.level + 1] if node.level else []
            place = ".".join([*start, *(node.module or "").split(".")]).strip(".")
            yield from (f"{place}.{name.name}" for name in node.names)


def main(package: str, table: str) -> None:
    with ZipFile(package) as book, open(table, "w", newline="") as file:
        rows = csv.writer(file, lineterminator="\n")
        rows.writerow(["part", "file", "knows"])
        for name in sorted(book.namelist()):
            folder = name.split("/")[:-1]
            if folder[:2] not in (["django", "db"], ["django", "template"]):
                continue
            if not name.endswith(".py"):
                continue
            names = (one.split(".") for one in known(book.read(name), folder))
            parts = {n[1] for n in names if n[0] == "django" and len(n) > 1}
            others = " ".join(sorted(parts - {folder[1]}))
            rows.writerow([folder[1], "/".join(name.split("/")[2:]), others])


if __name__ == "__main__":
    main(*sys.argv[1:])
