"""What must be done before what? A new version of Rides goes to its users."""

from graphlib import CycleError, TopologicalSorter

type Needs = dict[str, list[str]]  # what must be finished before each task?

RELEASE: Needs = {
    "tell the users": ["start the server"],
    "start the server": ["build", "change the database"],
    "change the database": ["save the database", "test"],
    "test": ["write the code"],
    "build": ["write the code"],
    "save the database": [],
    "write the code": [],
}


def order(needs: Needs) -> list[str]:
    """For every task: first everything that it needs, and then the task itself."""
    done: list[str] = []
    path: list[str] = []  # the tasks that we have begun, and not yet finished

    def visit(task: str) -> None:
        if task in done:
            return
        if task in path:
            circle = [*path[path.index(task) :], task]
            raise ValueError("a circle: " + " needs ".join(circle))
        path.append(task)
        for other in needs[task]:
            visit(other)
        done.append(path.pop())

    for task in needs:
        visit(task)
    return done


if __name__ == "__main__":
    print("one after the other:", ", ".join(order(RELEASE)))

    print("\nthe same with graphlib, and everything possible at the same time:")
    sorter = TopologicalSorter(RELEASE)
    sorter.prepare()
    while sorter.is_active():
        ready = sorter.get_ready()
        print("  " + " + ".join(sorted(ready)))
        sorter.done(*ready)

    RELEASE["write the code"].append("tell the users")  # somebody has promised too much
    try:
        order(RELEASE)
    except ValueError as error:
        print("\nour own order:", error)
    try:
        TopologicalSorter(RELEASE).prepare()
    except CycleError as error:
        print("graphlib:     ", error)
