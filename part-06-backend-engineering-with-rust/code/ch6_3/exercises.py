"""The answers of chapter 6.3 that need a computer.

python exercises.py
"""

import statistics
from collections.abc import Iterator

from doors import letter, office, small
from measure import beside, crowd, tiny


def in_pieces(body: bytes, size: int) -> Iterator[bytes]:
    """Write a body in pieces: the length in base 16, the piece, and an empty piece at the end."""
    for begin in range(0, len(body), size):
        piece = body[begin : begin + size]
        yield f"{len(piece):x}\r\n".encode() + piece + b"\r\n"
    yield b"0\r\n\r\n"


def share(workers: int, work: float, per_second: float, late: float) -> float:
    """The share of the guests who wait longer than `late`, if every worker has its own guests."""
    return per_second * max(work - late, 0) / workers


def ahead() -> None:
    """Exercise 12: sixteen letters in one go, as the tables on the web do it."""
    print("\nletters in a second, one core for the crowd and the server")
    print(f"{'letters ahead':<16}" + "".join(f"{count:>12}" for count in (1, 4, 16)))
    for name in ("axum", "actix"):
        with (
            office() as folder,
            small(["taskset", "-c", "0", tiny(name)], folder / "log") as door,
        ):
            cells = []
            for count in (1, 4, 16):
                how = ("seconds=1", "warm=0", f"ahead={count}")
                signs = letter("GET /")
                runs = [
                    crowd(door.port, signs, folder, *how, core=[0]) for _ in range(5)
                ]
                cells.append(statistics.median(run["per_second"] for run in runs))
        print(f"{name:<16}" + "".join(f"{cell:>12,.0f}" for cell in cells))


def main() -> None:
    """All answers, one after the other."""
    price = "7.20 €"
    print(
        f"{price!r}: {len(price)} letters for people, {len(price.encode())} signs on the line"
    )
    print(b"".join(in_pieces(b"black umbrella", 5)))
    print(
        f"\n8 workers, 100 ms of work, 4 times a second, late after 20 ms: "
        f"{share(8, 0.1, 4, 0.02):.1%}"
    )
    late, _, _ = beside("actix", "/heavy", 2_000, 8)
    print(
        f"2 workers, 300 ms of work, once a second, late after 50 ms: "
        f"{share(2, 0.3, 1, 0.05):.1%}, measured {late}"
    )
    ahead()


if __name__ == "__main__":
    main()
