"""The data of the chapter's chart of times: for each map maker and number of points the fastest
of the four runs.

Run from this folder: python fit_times.py (writes ../python/fit_times.csv)
"""

import re
from pathlib import Path

PYTHON = re.compile(r"time map (.+?) +(\d+) +(\d+\.\d+) s")
RUST = re.compile(r"time t-SNE +(\d+) +(\d+\.\d+) s +(\d+\.\d+) s")

fastest: dict[tuple[str, int], float] = {}


def note(method: str, points: str, seconds: float) -> None:
    key = method, int(points)
    fastest[key] = min(seconds, fastest.get(key, float("inf")))


for run in Path("timings").glob("run*.out"):
    for found in PYTHON.finditer(run.read_text()):
        note(found[1], found[2], float(found[3]))
for run in Path("reduce-rs").glob("run*.out"):
    for found in RUST.finditer(run.read_text()):
        note("t-SNE, reduce-rs", found[1], float(found[2]) + float(found[3]))
rows = ["method,points,seconds"]
rows += [f'"{name}",{n},{s:.2f}' for (name, n), s in sorted(fastest.items())]
Path("../python/fit_times.csv").write_text("\n".join(rows) + "\n")
print("\n".join(rows))
