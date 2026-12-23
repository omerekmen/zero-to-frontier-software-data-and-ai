"""Three jobs and one core: who waits how long? Checks the worked example of the chapter."""

JOBS = {"report": 8, "order": 2, "price": 1}  # all of them arrive at the time 0


def in_order(jobs: dict[str, int]) -> list[str]:
    """One after the other. Returns who has the core in each unit of time."""
    return [name for name, length in jobs.items() for _ in range(length)]


def shortest_first(jobs: dict[str, int]) -> list[str]:
    return in_order(dict(sorted(jobs.items(), key=lambda job: job[1])))


def in_turns(jobs: dict[str, int]) -> list[str]:
    """Everybody gets the core for one unit, and then goes to the end of the queue."""
    queue, plan = list(jobs.items()), []
    while queue:
        name, left = queue.pop(0)
        plan.append(name)
        if left > 1:
            queue.append((name, left - 1))
    return plan


def show(jobs: dict[str, int]) -> None:
    """Prints who has the core in each unit of time, and when each job is finished."""
    for rule in (in_order, shortest_first, in_turns):
        plan = rule(jobs)
        ends = {name: len(plan) - plan[::-1].index(name) for name in jobs}
        mean = sum(ends.values()) / len(ends)
        picture = " ".join(name[0].upper() for name in plan)
        print(f"{rule.__name__:15} {picture}   {ends}, on average {mean:.2f}")


if __name__ == "__main__":
    show(JOBS)
