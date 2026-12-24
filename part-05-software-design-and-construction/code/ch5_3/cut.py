"""Two arrows of asyncio, and what hangs on them."""

import csv
from pathlib import Path

from arrows import Graph, average_reach, draw, folder_of, largest_circle, reach

GENERAL = "asyncio.events"
SPECIAL = {"asyncio.unix_events", "asyncio.windows_events"}


def without(graph: Graph, start: str, ends: set[str]) -> Graph:
    return {
        name: known - ends if name == start else known for name, known in graph.items()
    }


def in_order(graph: Graph) -> list[str]:
    """Whoever knows nobody comes first. In a circle, somebody has to begin."""
    order: list[str] = []
    waiting = sorted(graph, key=lambda name: (len(reach(graph, name)), name))
    while waiting:
        ready = [name for name in waiting if graph[name] <= {*order, name}]
        order.append((ready or waiting)[0])
        waiting.remove(order[-1])
    return order


def describe(title: str, graph: Graph) -> None:
    arrows = sum(map(len, graph.values()))
    print(f"{title:14}{arrows:4} arrows, average reach {average_reach(graph):.1%}")
    print(f"{'':14}circle of {len(largest_circle(graph))} modules,", end=" ")
    print(f"events.py reaches {len(reach(graph, GENERAL)) - 1} others")


if __name__ == "__main__":
    graph = draw(folder_of("asyncio"))
    cut = without(graph, GENERAL, SPECIAL)
    describe("asyncio", graph)
    describe("without two", cut)
    order = in_order(cut)
    against = 0
    with (Path(__file__).parent / "asyncio.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("row", "column", "module", "knows", "cut"))
        for row, name in enumerate(order):
            for other in sorted(graph[name], key=order.index):
                column = order.index(other)
                against += column > row
                gone = name == GENERAL and other in SPECIAL
                writer.writerow((row, column, name, other, int(gone)))
    print(f"{against} arrows point against the order")
