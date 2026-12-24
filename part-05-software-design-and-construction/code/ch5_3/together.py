"""Do modules that know each other also change together? Eight years of pytest."""

import csv
from collections import deque
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

from arrows import Graph, draw, folder_of

HISTORY = Path(__file__).parent / "history" / "pytest.csv"
MOST = 10  # a change to more modules than this is spring cleaning
FEWEST = 20  # whoever has changed less often says too little


class Pair(NamedTuple):
    names: tuple[str, str]
    steps: int  # how many arrows lie between them, 0 if there is no way
    both: int  # changes to both at once
    share: float  # of the changes to the quieter one
    chance: float  # changes to both, if everybody changed independently


def changes() -> list[set[str]]:
    with HISTORY.open(newline="") as file:
        return [set(row["modules"].split()) for row in csv.DictReader(file)]


def steps_from(graph: Graph, start: str) -> dict[str, int]:
    """The wave of chapter 4.12: how many arrows away is everybody?"""
    steps = {start: 0}
    queue = deque([start])
    while queue:
        name = queue.popleft()
        for other in graph[name] - steps.keys():
            steps[other] = steps[name] + 1
            queue.append(other)
    return steps


def pairs(graph: Graph, history: list[set[str]]) -> list[Pair]:
    born: dict[str, int] = {}
    where: dict[str, set[int]] = {name: set() for name in graph}
    for day, names in enumerate(history):
        for name in names:
            born.setdefault(name, day)
            if len(names) <= MOST and name in where:
                where[name].add(day)
    usual = [day for day, names in enumerate(history) if len(names) <= MOST]
    far = {name: steps_from(graph, name) for name in graph}
    result = []
    for a, b in combinations(sorted(graph.keys() & born.keys()), 2):
        since = max(born[a], born[b])
        days_a = {day for day in where[a] if day >= since}
        days_b = {day for day in where[b] if day >= since}
        quieter = min(len(days_a), len(days_b))
        if quieter < FEWEST:
            continue
        ways = [far[a].get(b), far[b].get(a)]
        steps = min((way for way in ways if way), default=0)
        both = len(days_a & days_b)
        days = sum(day >= since for day in usual)
        chance = len(days_a) * len(days_b) / days
        result.append(Pair((a, b), steps, both, both / quieter, chance))
    return result


def short_names(graph: Graph) -> Graph:
    cut = {name: name.removeprefix("_pytest.") for name in graph}
    return {cut[name]: {cut[other] for other in graph[name]} for name in graph}


if __name__ == "__main__":
    history = changes()
    print(f"{len(history)} changes")
    for most in (1, 2, 3):
        share = sum(len(names) <= most for names in history) / len(history)
        print(f"  {share:.1%} touch {most} module{'s' * (most > 1)} at most")
    found = pairs(short_names(draw(folder_of("_pytest"))), history)
    print(f"{len(found)} pairs")
    print("  steps   pairs  never together  share  against chance")
    groups = {"1": [1], "2": [2], "3+": range(3, 99), "no way": [0]}
    for title, steps in groups.items():
        group = [pair for pair in found if pair.steps in steps]
        never = sum(pair.both == 0 for pair in group) / len(group)
        share = sum(pair.share for pair in group) / len(group)
        ratio = sum(pair.both for pair in group) / sum(pair.chance for pair in group)
        print(f"  {title:7}{len(group):6}{never:14.0%}{share:9.1%}{ratio:12.2f}")
    direct = sorted((pair.both for pair in found if pair.steps == 1), reverse=True)
    top = sum(direct[: len(direct) // 5]) / sum(direct)
    print(f"a fifth of the arrows carries {top:.0%} of the common changes")
    for title, near in (("with an arrow", True), ("without an arrow", False)):
        print(title)
        some = [pair for pair in found if (pair.steps == 1) == near]
        for pair in sorted(some, key=lambda pair: -pair.share)[:4]:
            print(
                f"  {' and '.join(pair.names):34}{pair.both:3} times{pair.share:7.0%}"
            )
