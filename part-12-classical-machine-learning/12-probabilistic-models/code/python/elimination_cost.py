"""What exact inference costs: the largest table that variable elimination has to build, in
thirteen real networks and in square grids. Only the graph is needed to find out."""

import math

import numpy as np

from data import network

type Graph = dict[str, set[str]]
REAL = [
    "child",
    "insurance",
    "alarm",
    "water",
    "mildew",
    "barley",
    "hailfinder",
    "hepar2",
    "win95pts",
    "munin1",
    "andes",
    "pigs",
    "link",
]


def neighbours(parents: dict[str, list[str]]) -> Graph:
    """Who appears in a table together: children, parents, and parents of one child."""
    graph: Graph = {name: set() for name in parents}
    for child, others in parents.items():
        family = {child, *others}
        for name in family:
            graph[name] |= family - {name}
    return graph


def largest_table(
    graph: Graph, size: dict[str, int], order: str, seed: int = 0
) -> float:
    """log10 of the entries in the largest product when all variables are summed out."""
    graph = {name: set(near) for name, near in graph.items()}
    rng, largest = np.random.default_rng(seed), 0.0

    def cost(name: str) -> float:
        return math.log10(size[name]) + sum(math.log10(size[n]) for n in graph[name])

    while graph:
        names = list(graph)
        name = (
            min(names, key=cost)
            if order == "greedy"
            else names[rng.integers(len(names))]
        )
        largest = max(largest, cost(name))
        near = graph.pop(name)
        for other in near:  # the message ties all neighbours together
            graph[other] |= near - {other}
            graph[other].discard(name)
    return largest


def power(x: float) -> str:
    return f"{10**x:,.0f}" if x < 5 else f"10^{x:.0f}"


if __name__ == "__main__":
    print(
        "network     variables   joint states   largest table: greedy order, random orders"
    )
    for name in REAL:
        model = network(name)
        size = {v: len(states) for v, (states, _, _) in model.items()}
        graph = neighbours({v: parents for v, (_, parents, _) in model.items()})
        states = sum(math.log10(s) for s in size.values())
        greedy = largest_table(graph, size, "greedy")
        random = np.median([largest_table(graph, size, "random", s) for s in range(5)])
        print(
            f"{name:12s}{len(size):8d}   {power(states):>12s}   "
            f"{power(greedy):>12s} {power(float(random)):>12s}"
        )
    print(
        "\nGrids of n x n variables with two states, each tied to its four neighbours"
    )
    for n in (5, 10, 20, 30):
        parents = {
            f"{i},{j}": [f"{i - 1},{j}"] * (i > 0) + [f"{i},{j - 1}"] * (j > 0)
            for i in range(n)
            for j in range(n)
        }
        # without the ties between the two parents of a variable
        graph = {name: set() for name in parents}
        for child, others in parents.items():
            for other in others:
                graph[child].add(other)
                graph[other].add(child)
        largest = largest_table(graph, dict.fromkeys(parents, 2), "greedy")
        print(
            f"  n = {n:2d}: {n * n:4d} variables, largest table 2^{largest / math.log10(2):.0f}"
        )
