"""Asks PostgreSQL a question, and also how it has found the answer."""

import json
from collections.abc import Iterator
from dataclasses import dataclass

from own import Line


@dataclass(frozen=True)
class Node:
    """One step of a plan. It takes rows from the steps below it, and hands rows up."""

    kind: str
    on: str
    expected: float
    found: float
    looks: int  # so many times, somebody has looked at a page
    pages: int  # so many of them had to be fetched, and each one only once
    ms: float
    below: tuple[Node, ...]

    @classmethod
    def read(cls, plan: dict[str, object]) -> Node:
        """Makes a node out of the JSON of PostgreSQL."""

        def number(name: str) -> float:
            return float(str(plan.get(name, 0)))

        loops = number("Actual Loops")
        below = plan.get("Plans", [])
        assert isinstance(below, list)
        return cls(
            kind=str(plan["Node Type"]),
            on=str(plan.get("Index Name") or plan.get("Relation Name") or ""),
            expected=number("Plan Rows"),
            found=number("Actual Rows") * loops,
            looks=int(number("Shared Hit Blocks") + number("Shared Read Blocks")),
            pages=int(number("Shared Read Blocks")),
            ms=number("Actual Total Time") * loops,
            below=tuple(map(cls.read, below)),
        )

    def __iter__(self) -> Iterator[Node]:
        yield self
        for node in self.below:
            yield from node

    def way(self) -> str:
        """The names of the tables and lists, in the order in which they are needed."""
        return ", ".join(f"{node.kind} {node.on}" for node in self if node.on)


def ask(line: Line, question: str, *values: object, cold: bool = False) -> Node:
    """Asks once. With `cold`, no page is in memory yet, so every page has to be fetched."""
    if cold:
        line.execute("CREATE EXTENSION IF NOT EXISTS pg_buffercache")
        line.execute("SELECT pg_buffercache_evict_all()")
    told = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + question
    answer = line.execute(told.encode(), values or None).fetchone()
    assert answer is not None
    text = answer[0] if isinstance(answer[0], list) else json.loads(str(answer[0]))
    return Node.read(text[0]["Plan"])


def quickly(line: Line, question: str, *values: object, times: int = 11) -> float:
    """Milliseconds, if all pages are in memory. The middle one of a few."""
    return sorted(ask(line, question, *values).ms for _ in range(times))[times // 2]
