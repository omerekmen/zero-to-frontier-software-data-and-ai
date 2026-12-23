"""Exact inference in a Bayesian network by variable elimination. Every table is an array
with one named axis per variable. A query multiplies tables and sums variables out."""

import math
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np

from data import network

type Array = np.ndarray


@dataclass(frozen=True)
class Table:
    names: tuple[str, ...]
    values: Array

    def given(self, seen: dict[str, int]) -> "Table":
        """The part of the table that agrees with what was seen."""
        index = tuple(seen.get(name, slice(None)) for name in self.names)
        return Table(tuple(n for n in self.names if n not in seen), self.values[index])


def multiply(tables: list[Table], without: str | None = None) -> Table:
    """The product of the tables, with one variable summed out."""
    names = list(dict.fromkeys(name for t in tables for name in t.names))
    keep = tuple(name for name in names if name != without)
    parts: list[Any] = []
    for t in tables:
        parts += [t.values, [names.index(name) for name in t.names]]
    return Table(keep, np.einsum(*parts, [names.index(n) for n in keep], optimize=True))


class Network:
    """The joint probability is the product of one table p(child | parents) per variable.
    The last axis of a table belongs to the child."""

    def __init__(self, tables: dict[str, Table]):
        self.tables = tables
        self.size = {name: t.values.shape[-1] for name, t in tables.items()}
        self.largest = 0  # entries in the largest product of the last query

    def ancestors(self, names: set[str]) -> set[str]:
        """The variables themselves and everything that leads to them."""
        found, todo = set(names), list(names)
        while todo:
            parents = set(self.tables[todo.pop()].names) - found
            found |= parents
            todo += parents
        return found

    def ask(self, target: str, seen: dict[str, int]) -> Array:
        """p(target | seen)."""
        needed = self.ancestors({target, *seen})  # the rest sums to 1
        tables = [self.tables[name].given(seen) for name in needed]
        hidden = sorted(needed - {target, *seen})

        def cost(name: str) -> int:
            joined = {n for t in tables if name in t.names for n in t.names}
            return math.prod(self.size[n] for n in joined)

        self.largest = 0
        while hidden:
            name = min(hidden, key=cost)  # the cheapest variable goes first
            self.largest = max(self.largest, cost(name))
            hidden.remove(name)
            message = multiply([t for t in tables if name in t.names], without=name)
            tables = [t for t in tables if name not in t.names] + [message]
        p = multiply(tables).values
        return p / p.sum()


def load(name: str) -> Network:
    """A network of the bnlearn repository."""
    return Network(
        {
            child: Table((*parents, child), values)
            for child, (_, parents, values) in network(name).items()
        }
    )


def by_listing(net: Network, target: str, seen: dict[str, int]) -> Array:
    """The same answer from the whole joint table, for small networks."""
    names, answer = list(net.tables), np.zeros(net.size[target])
    for states in product(*(range(net.size[name]) for name in names)):
        x = dict(zip(names, states, strict=True))
        if all(x[name] == s for name, s in seen.items()):
            answer[x[target]] += math.prod(
                float(t.values[tuple(x[n] for n in t.names)])
                for t in net.tables.values()
            )
    return answer / answer.sum()


if __name__ == "__main__":
    small = Network(
        {
            "bug": Table(("bug",), np.array([0.9, 0.1])),
            "peak": Table(("peak",), np.array([0.8, 0.2])),
            "alarm": Table(
                ("bug", "peak", "alarm"),
                np.array([[[0.95, 0.05], [0.7, 0.3]], [[0.1, 0.9], [0.05, 0.95]]]),
            ),
        }
    )
    print("The alarm of the worked example")
    for seen in ({}, {"alarm": 1}, {"alarm": 1, "peak": 1}, {"alarm": 1, "peak": 0}):
        print(f"  P(bug | {seen}) = {small.ask('bug', seen)[1]:.3f}")

    chest = load("asia")
    yes = 0
    print(
        "\nThe chest clinic, 8 variables: P(lung cancer), P(tuberculosis), P(bronchitis)"
    )
    steps: list[dict[str, int]] = [{}]
    for name in ("dysp", "xray", "smoke"):
        steps.append({**steps[-1], name: yes})
    steps.append({"dysp": yes, "xray": yes, "smoke": 1, "asia": yes})
    worst = 0.0
    for seen in steps:
        said = ", ".join(f"{n} {'yes' if s == yes else 'no'}" for n, s in seen.items())
        answers = [chest.ask(name, seen) for name in ("lung", "tub", "bronc")]
        for name, answer in zip(("lung", "tub", "bronc"), answers, strict=True):
            worst = max(worst, abs(answer - by_listing(chest, name, seen)).max())
        print(f"  {said or 'nothing known':38s}", *(f"{a[yes]:.3f}" for a in answers))
    print(f"  largest difference from listing all 256 cases: {worst:.0e}")

    alarm = load("alarm")
    everything = math.prod(alarm.size.values())
    print(f"\nALARM, {len(alarm.size)} variables, {everything:.1e} joint states")
    for seen in ({}, {"BP": 0, "EXPCO2": 1, "HRBP": 2}):
        rest, entries = [name for name in alarm.tables if name not in seen], []
        for name in rest:
            alarm.ask(name, seen)
            entries.append(alarm.largest)
        print(
            f"  {len(seen)} seen: {len(rest)} answers, "
            f"largest table {max(entries)} entries, typical {np.median(entries):.0f}"
        )
