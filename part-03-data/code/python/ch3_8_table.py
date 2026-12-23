"""Chapter 3.8: Parquet files plus a log of commits, a lakehouse table format in miniature."""

import json
import os
import uuid
from pathlib import Path
from typing import Any

import polars as pl


class Conflict(Exception):
    """Another writer committed this version first."""


class Table:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.log = root / "_log"
        self.log.mkdir(parents=True, exist_ok=True)

    def version(self) -> int:
        """The latest committed version, or -1 for an empty table."""
        return max((int(p.stem) for p in self.log.glob("*.json")), default=-1)

    def entry(self, version: int) -> dict[str, Any]:
        return json.loads((self.log / f"{version:05d}.json").read_text())

    def files(self, version: int | None = None) -> list[str]:
        """Replay the log up to a version: the data files that made up the table then."""
        last = self.version() if version is None else version
        live: list[str] = []
        for v in range(last + 1):
            entry = self.entry(v)
            live = [f for f in live if f not in entry["remove"]] + entry["add"]
        return live

    def read(self, version: int | None = None) -> pl.DataFrame:
        return pl.read_parquet([self.root / f for f in self.files(version)])

    def write_file(self, df: pl.DataFrame) -> str:
        # A new name every time: a data file, once written, never changes
        name = f"{uuid.uuid4().hex}.parquet"
        df.write_parquet(self.root / name)
        return name

    def commit(self, base: int, add: list[str], remove: list[str], op: str) -> int:
        """Publish version base + 1 in one step, or fail if another writer got there first."""
        version = base + 1
        tmp = self.log / f"{uuid.uuid4().hex}.tmp"
        tmp.write_text(json.dumps({"op": op, "add": add, "remove": remove}))
        try:
            os.link(tmp, self.log / f"{version:05d}.json")  # fails if the name exists
        except FileExistsError:
            raise Conflict(f"version {version} already exists") from None
        finally:
            tmp.unlink()
        return version

    def append(self, df: pl.DataFrame) -> int:
        base = self.version()
        return self.commit(base, [self.write_file(df)], [], "append")

    def delete(self, where: pl.Expr) -> int:
        """Copy on write: rewrite only the files that hold rows to delete."""
        base = self.version()
        add, remove = [], []
        for name in self.files(base):
            df = pl.read_parquet(self.root / name)
            if df.filter(where).height > 0:
                remove.append(name)
                add.append(self.write_file(df.filter(~where.fill_null(False))))
        return self.commit(base, add, remove, "delete")

    def compact(self) -> int:
        """Rewrite all live files as one; the rows do not change."""
        base = self.version()
        return self.commit(
            base, [self.write_file(self.read(base))], self.files(base), "compact"
        )

    def vacuum(self, keep_from: int) -> int:
        """Delete data files that no version from keep_from onwards needs."""
        needed: set[str] = set()
        for v in range(keep_from, self.version() + 1):
            needed.update(self.files(v))
        gone = [p for p in self.root.glob("*.parquet") if p.name not in needed]
        for p in gone:
            p.unlink()
        return len(gone)
