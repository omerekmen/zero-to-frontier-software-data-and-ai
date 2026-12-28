"""Three jobs of one week each. One after the other, or all of them at once?"""

from collections.abc import Sequence


def one_by_one(jobs: Sequence[float]) -> list[float]:
    """After how many weeks is each job finished?"""
    return [sum(jobs[: n + 1]) for n in range(len(jobs))]


def all_at_once(jobs: Sequence[float]) -> list[float]:
    """Every day, each job that is still open gets an equal part of the time."""
    result, clock, done = [], 0.0, 0.0
    for n, weeks in enumerate(sorted(jobs)):
        clock += (weeks - done) * (len(jobs) - n)
        done = weeks
        result.append(clock)
    return result


def main() -> None:
    for name, way in (("one by one ", one_by_one), ("all at once", all_at_once)):
        weeks = way([1, 1, 1])
        print(
            f"{name}  finished after {', '.join(f'{w:g}' for w in weeks)} weeks,",
            end="",
        )
        print(f" on average {sum(weeks) / len(weeks):g}")


if __name__ == "__main__":
    main()
