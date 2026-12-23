"""Writes the data for the two Rust crates into for_rust/: one series per line, a bar before
the values that came next."""

from pathlib import Path

import numpy as np

from data import air, m3, nile, seatbelts

type Array = np.ndarray


def line(past: Array, future: Array | None = None) -> str:
    out = ",".join(repr(float(v)) for v in past)
    return (
        out if future is None else out + "|" + ",".join(repr(float(v)) for v in future)
    )


if __name__ == "__main__":
    folder = Path(__file__).parent / "for_rust"
    folder.mkdir(exist_ok=True)
    belts = seatbelts()
    monthly = m3("MONTHLY")
    files = {
        "nile.txt": [line(nile()[1])],
        "air.txt": [line(air())],
        "seatbelts.txt": [
            line(np.log(belts["drivers"].to_numpy(float))),
            line(np.log(belts["PetrolPrice"].to_numpy())),
            line(belts["law"].to_numpy(float)),
        ],
        "m3_monthly.txt": [line(s.past, s.future) for s in monthly],
    }
    for name, lines in files.items():
        (folder / name).write_text("\n".join(lines) + "\n")
        print(f"{name:16s} {len(lines):5,d} lines")
