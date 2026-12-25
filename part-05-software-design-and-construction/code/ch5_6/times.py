"""How long does the net take? All 330 nights, with files and without them."""

import time
from collections.abc import Callable

import finished
from cellar import night as old
from nights import HERE, load, play


def milliseconds(work: Callable[[], object]) -> float:
    start = time.perf_counter()
    work()
    return (time.perf_counter() - start) * 1000


def main() -> None:
    nights = [
        *load(HERE / "november.txt"),
        *load(HERE / "invented.txt"),
    ]
    ready = [
        (
            [
                (f[0], f[1], int(f[2]))
                for line in night.rides.split("\n")
                if len(f := line.split(";")) == 3 and f[1] in ("card", "cash")
            ],
            night.today,
        )
        for night, _ in nights
    ]
    files = min(
        milliseconds(lambda: [play(old, night) for night, _ in nights])
        for _ in range(5)
    )
    alone = min(
        milliseconds(lambda: [finished.settle(*one) for one in ready]) for _ in range(5)
    )
    print(f"{len(nights)} nights with folders and files: {files:6.1f} ms")
    print(f"{len(nights)} times only settle:            {alone:6.1f} ms")


if __name__ == "__main__":
    main()
