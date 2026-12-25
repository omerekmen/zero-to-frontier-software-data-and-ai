"""The range of every time over the four rounds."""

import re
from pathlib import Path

HERE = Path(__file__).parent
KINDS = {
    "330 nights with files, Python": r"files: +([\d.]+) ms",
    "330 times only settle, Python": r"settle: +([\d.]+) ms",
    "330 nights without files, Rust": r"^([\d.]+) ms$",
}


def main() -> None:
    text = "".join(file.read_text() for file in sorted(HERE.glob("times_*.txt")))
    for kind, pattern in KINDS.items():
        values = sorted(map(float, re.findall(pattern, text, re.MULTILINE)))
        print(f"{kind:32}{values[0]:7} to {values[-1]:7} ms")


if __name__ == "__main__":
    main()
