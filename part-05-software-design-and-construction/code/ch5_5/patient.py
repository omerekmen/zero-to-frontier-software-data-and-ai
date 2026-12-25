"""Two tests for a kitchen that is not always equally fast. One sleeps, and one waits."""

import random
import time
from collections.abc import Callable
from threading import Timer

RUNS = 40


def sleeps(ready: Callable[[], bool]) -> bool:
    time.sleep(0.15)  # this has always been enough so far
    return ready()


def waits(ready: Callable[[], bool], seconds: float = 5) -> bool:
    end = time.monotonic() + seconds
    while not ready() and time.monotonic() < end:
        time.sleep(0.005)
    return ready()


def green(test: Callable[[Callable[[], bool]], bool], cooking: float) -> bool:
    served: list[str] = []
    Timer(cooking, served.append, ["pizza"]).start()
    result = test(lambda: served == ["pizza"])
    while not served:  # the next guest must not get this pizza
        time.sleep(0.005)
    return result


def main() -> None:
    for name, test in (("sleeps", sleeps), ("waits", waits)):
        dice = random.Random(5)
        start = time.perf_counter()
        red = sum(
            not green(test, dice.choice([0.02, 0.06, 0.1, 0.18])) for _ in range(RUNS)
        )
        print(
            f"{name:7} red in {red:2} of {RUNS} runs, {time.perf_counter() - start:.1f} seconds"
        )


if __name__ == "__main__":
    main()
