"""The range of every time over the four rounds."""

import re
from pathlib import Path

HERE = Path(__file__).parent


def show(title: str, numbers: list[str]) -> None:
    values = sorted(map(float, numbers))
    print(f"{title:32} {values[0]:7} to {values[-1]:7}")


def main() -> None:
    times = "".join(file.read_text() for file in sorted(HERE.glob("times_*.txt")))
    for kind in ("small", "medium", "contract", "large"):
        show(f"one {kind} test, ms", re.findall(rf"{kind} .*? ([\d.]+) ms", times))
    patient = "".join(file.read_text() for file in sorted(HERE.glob("patient_*.txt")))
    for name in ("sleeps", "waits"):
        show(
            f"a test that {name}, s",
            re.findall(rf"{name} .*? ([\d.]+) seconds", patient),
        )
    every = "".join(file.read_text() for file in sorted(HERE.glob("all_*.txt")))
    show("a million bills in Rust, ms", re.findall(r"(\d+) ms", every))


if __name__ == "__main__":
    main()
