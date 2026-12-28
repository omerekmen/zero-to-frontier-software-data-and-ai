"""Which rooms of a program call each other, year after year? Reads the sources on PyPI.

Nothing is unpacked, installed or started. For every year, it takes the highest finished
version, compares it with the SHA-256 that PyPI names, and reads the lines that begin with
`import` or `from`. A room is a folder with an `__init__.py`.

Usage: python3.15 aging/fetch.py FOLDER      (about 900 MB)
"""

import csv
import hashlib
import io
import json
import re
import sys
import tarfile
import zipfile
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.request import urlopen

PROGRAMS = {
    "Airflow": ("apache-airflow", "airflow"),
    "Celery": ("celery", "celery"),
    "Django": ("Django", "django"),
    "pandas": ("pandas", "pandas"),
    "scikit-learn": ("scikit-learn", "sklearn"),
    "Scrapy": ("Scrapy", "scrapy"),
    "Sphinx": ("Sphinx", "sphinx"),
    "SQLAlchemy": ("SQLAlchemy", "sqlalchemy"),
    "Superset": ("apache-superset", "superset"),
}
YEARS = range(2014, 2027)
FINISHED = re.compile(r"\d+(\.\d+)*(\.post\d+)?")
IMPORT = re.compile(
    r"^[ \t]*(?:from[ \t]+(\.*[\w.]*)[ \t]+import[ \t]+\(?([^#\n]*)|import[ \t]+([^#\n]+))",
    re.MULTILINE,
)

type Files = dict[str, str]
type Arrows = set[tuple[str, str]]


def newest_of_the_year(name: str) -> dict[int, dict[str, Any]]:
    """The highest finished version of every year that has a packed source."""
    with urlopen(f"https://pypi.org/pypi/{name}/json", timeout=60) as answer:
        releases = json.load(answer)["releases"]
    found: dict[int, dict[str, Any]] = {}
    for version, files in releases.items():
        for file in files:
            if (
                file["packagetype"] != "sdist"
                or file["yanked"]
                or not FINISHED.fullmatch(version)
            ):
                continue
            year, order = (
                int(file["upload_time"][:4]),
                [int(n) for n in re.findall(r"\d+", version)],
            )
            if year not in found or order > found[year]["order"]:
                found[year] = file | {"version": version, "order": order}
    return found


def packed(file: dict[str, Any], folder: Path) -> bytes:
    path: Path = folder / file["filename"]
    if not path.exists():
        with urlopen(file["url"], timeout=300) as answer:
            path.write_bytes(answer.read())
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != file["digests"]["sha256"]:
        raise SystemExit(f"{path} is not the file that PyPI names")
    return data


def sources(data: bytes, package: str) -> Files:
    """The Python files of the package, by their path, for example `db/models/base.py`."""
    texts: Files = {}
    for path, content in members(data):
        parts = path.split("/")
        if package in parts and path.endswith(".py"):
            inner = "/".join(parts[parts.index(package) + 1 :])
            texts.setdefault(inner, content().decode("utf-8", "replace"))
    return texts


def members(data: bytes) -> Iterator[tuple[str, Any]]:
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as pack:
            for name in pack.namelist():
                yield name, lambda name=name: pack.read(name)
        return
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar:
            if member.isfile() and (file := tar.extractfile(member)):
                yield member.name, file.read


def arrows(texts: Files, package: str) -> tuple[set[str], Arrows]:
    """The rooms of a program, and who names whom."""
    rooms = {
        path.split("/")[0]
        for path in texts
        if path.count("/") == 1 and path.endswith("/__init__.py")
    }
    rooms -= {
        "tests",
        "test",
        "testing",
        "migrations",
        "vendor",
        "_vendor",
        "externals",
    }
    found: Arrows = set()
    for path, text in texts.items():
        here = path.split("/")
        if here[0] not in rooms or "tests" in here:
            continue
        for start, names, plain in IMPORT.findall(text):
            for target in targets(here, start, names, plain, package):
                if target in rooms and target != here[0]:
                    found.add((here[0], target))
    return rooms, found


def targets(
    here: list[str], start: str, names: str, plain: str, package: str
) -> Iterator[str]:
    """The first folder behind the name of the package. There are four ways to write it."""
    if plain:
        for name in plain.split(","):
            parts = name.split()[0].split(".") if name.split() else [""]
            if parts[0] == package and len(parts) > 1:
                yield parts[1]
        return
    dots = len(start) - len(start.lstrip("."))
    parts = [part for part in start.lstrip(".").split(".") if part]
    if dots:
        parts = [*here[: len(here) - dots], *parts]
    elif parts[:1] == [package]:
        parts = parts[1:]
    else:
        return
    if parts:
        yield parts[0]
    else:
        yield from (
            name.split()[0]
            for name in names.replace(")", "").split(",")
            if name.split()
        )


def main(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    years: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for program, (name, package) in PROGRAMS.items():
        for year, file in sorted(newest_of_the_year(name).items()):
            if year not in YEARS:
                continue
            rooms, found = arrows(sources(packed(file, folder), package), package)
            if not rooms:
                continue  # the source has moved into another package
            size = f"{len(rooms):3} rooms{len(found):5} arrows"
            print(f"{program:13}{year}  {file['version']:10}{size}", flush=True)
            for one, other in found:
                years[program, one, other].append(year)
    out = csv.writer(
        (Path(__file__).parent / "arrows.csv").open("w", newline=""),
        lineterminator="\n",
    )
    out.writerow(["program", "from", "to", "years"])
    for (program, one, other), when in sorted(years.items()):
        out.writerow([program, one, other, " ".join(map(str, when))])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
