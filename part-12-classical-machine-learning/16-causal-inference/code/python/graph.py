"""Causal graphs: arrows from causes to effects. They tell which columns must be held fixed
for a fair comparison, and which must not be touched."""

from collections.abc import Collection, Iterable
from itertools import combinations

type Graph = dict[str, set[str]]  # every node with its direct causes


def origins(graph: Graph, nodes: Iterable[str]) -> set[str]:
    """These nodes, and everything from which arrows lead to them."""
    found: set[str] = set()
    todo = list(nodes)
    while todo:
        node = todo.pop()
        if node not in found:
            found.add(node)
            todo.extend(graph[node])
    return found


def separated(graph: Graph, a: str, b: str, fixed: Collection[str] = ()) -> bool:
    """Are all paths between a and b blocked if some nodes are held fixed (d-separation)?
    Keep only the origins, link the causes of every common effect, forget the directions, and
    look for a way around the fixed nodes."""
    keep = origins(graph, {a, b, *fixed})
    links: dict[str, set[str]] = {node: set() for node in keep}
    for node in keep:
        for x, y in combinations({node, *graph[node]}, 2):
            links[x].add(y)
            links[y].add(x)
    seen, todo = set(fixed), [a]
    while todo:
        node = todo.pop()
        if node == b:
            return False
        if node not in seen:
            seen.add(node)
            todo.extend(links[node])
    return True


def fair_sets(
    graph: Graph, cause: str, effect: str, hidden: Collection[str] = ()
) -> list[set[str]]:
    """All smallest sets of columns that make the comparison fair (backdoor criterion): no
    column that the cause changes, and no open path once its own arrows are cut."""
    cut = {node: causes - {cause} for node, causes in graph.items()}
    allowed = [
        node
        for node in graph
        if node not in {effect, *hidden} and cause not in origins(graph, {node})
    ]
    fair: list[set[str]] = []
    for size in range(len(allowed) + 1):
        for chosen in map(set, combinations(allowed, size)):
            smaller = any(known <= chosen for known in fair)
            if not smaller and separated(cut, cause, effect, chosen):
                fair.append(chosen)
    return fair
