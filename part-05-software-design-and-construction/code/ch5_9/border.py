"""What does a border cost? The same small question, asked in three ways."""

import json
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from time import perf_counter

from rides.billing import Billing
from rides.road import Far

HERE = Path(__file__).parent


def nanoseconds(ask: Callable[[], object], times: int) -> float:
    """The middle one of 101 rounds."""
    rounds = []
    for _ in range(101):
        start = perf_counter()
        for _ in range(times):
            ask()
        rounds.append((perf_counter() - start) / times * 1e9)
    return sorted(rounds)[50]


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        near = Billing(Path(folder) / "near.db")
        command = [sys.executable, "-m", "rides.village", "billing", "0", folder]
        with subprocess.Popen(
            command, cwd=HERE, stdout=subprocess.PIPE, text=True
        ) as house:
            assert house.stdout
            port = int(house.stdout.readline())
            far = Far(port)

            def on_paper() -> object:
                """Only the packing: into JSON and back, twice."""
                words = json.loads(json.dumps([4.2]).encode())
                return json.loads(json.dumps(near.price(*words)).encode())

            assert near.price(4.2) == far.price(4.2) == on_paper() == 724
            ways: dict[str, tuple[Callable[[], object], int]] = {
                "over the shoulder": (lambda: near.price(4.2), 20_000),
                "written on paper": (on_paper, 200),
                "over the road": (lambda: far.price(4.2), 20),
            }
            for name, (ask, times) in ways.items():
                print(f"{name:20}{nanoseconds(ask, times):12,.0f} ns")
            house.kill()


if __name__ == "__main__":
    main()
