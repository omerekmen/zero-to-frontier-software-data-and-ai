"""The old and the new program get the same question. Only the old one answers."""

import datetime
from collections.abc import Callable

import finished
import paper
from nights import HERE, load
from steps import step_9 as before


def both[**P, R](
    old: Callable[P, R], new: Callable[P, object], notes: list[tuple[R, object]]
) -> Callable[P, R]:
    """Asks the new program, too, and writes down where it says something else."""

    def ask(*args: P.args, **kwargs: P.kwargs) -> R:
        answer = old(*args, **kwargs)
        try:
            other = new(*args, **kwargs)
        except Exception as problem:  # noqa: BLE001 - nobody else must notice it
            other = problem
        if other != answer:
            notes.append((answer, other))
        return answer

    return ask


def main() -> None:
    notes: list[tuple[dict[str, int], object]] = []

    def new(rides: list[finished.Ride], today: datetime.date) -> dict[str, int]:
        numbers = [(int(driver), paid, cents) for driver, paid, cents in rides]
        return {str(k): cents for k, cents in paper.settle(numbers, today).items()}

    settle = both(before.settle, new, notes)
    nights = [night for night, _ in load(HERE / "november.txt")]
    for night in nights:
        lines = [line.split(";") for line in night.rides.split()]
        rides = [(d, p, int(c)) for d, p, c in lines if p in ("card", "cash")]
        settle(rides, night.today)
    print(f"{len(nights)} nights, and {len(notes)} notes. The first one:")
    answer, other = notes[0]
    assert isinstance(other, dict)
    for driver, cents in answer.items():
        print(f"driver {driver:>2}: {cents / 100:7.2f} and {other[driver] / 100:7.2f}")


if __name__ == "__main__":
    main()
