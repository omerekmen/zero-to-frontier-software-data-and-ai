"""Does clean code cost time? One month of the museum, and then the same month many times."""

import gc
import time
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

from invoice import invoice, read_rides
from old import calc
from steps import step_3_leave_early, step_4_functions

HEADER, *RIDES = (
    Path(__file__)
    .with_name("november.csv")
    .read_text()
    .replace(".0,", ",")
    .splitlines()
)
WAITING_IS_USELESS = 100_000  # rides; the old program would need minutes for more


def milliseconds(work: Callable[[], object]) -> float:
    gc.collect()
    start = time.perf_counter()
    work()
    return (time.perf_counter() - start) * 1000


def compare(path: Path, times: int) -> list[float]:
    """The best time of every program. The rounds are mixed, so that a slow moment is fair."""
    path.write_text("\n".join([HEADER, *RIDES * times]) + "\n")
    programs: list[Callable[[], object]] = [
        lambda: calc(path.read_text().split("\n")),
        lambda: step_3_leave_early.invoice(path.read_text().split("\n")),
        lambda: step_4_functions.invoice(path.read_text().split("\n")),
        lambda: invoice(read_rides(path)),
    ]
    if times * len(RIDES) > WAITING_IS_USELESS:
        programs = programs[1:]
    rounds = [
        [milliseconds(program) for program in programs]
        for _ in range(100 if times == 1 else 4)
    ]
    return [min(column) for column in zip(*rounds, strict=True)]


if __name__ == "__main__":
    print("milliseconds for the invoice in Python")
    print("       rides       old     step 3     step 4   finished")
    with TemporaryDirectory() as folder:
        for times in (1, 50, 500):
            results = compare(Path(folder, "month.csv"), times)
            cells = ["-"] * (4 - len(results)) + [f"{result:.2f}" for result in results]
            print(
                f"{times * len(RIDES):12,}" + "".join(f"{cell:>11}" for cell in cells)
            )
