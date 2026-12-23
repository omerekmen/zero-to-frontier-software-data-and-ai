"""The data of the chapter's chart of times: for each method and number of points the fastest
of the four runs.

Run from this folder: python fit_times.py (writes ../python/fit_times.csv)
"""

import re
from pathlib import Path

LINE = re.compile(r"time (?:grow )?(.+?) +(\d+) +(\d+\.\d+) s")
NAMES = {
    ("timings", "k-means"): "k-means",
    ("timings", "Gaussian mixture"): "Gaussian mixture",
    ("timings", "DBSCAN"): "DBSCAN",
    ("timings", "HDBSCAN"): "HDBSCAN",
    ("timings", "Ward"): "Ward",
    ("hdbscan", "fast_hdbscan"): "fast_hdbscan",
    ("clusters-rs", "Ward"): "Ward from means",
}

fastest: dict[tuple[str, int], float] = {}
for (program, method), name in NAMES.items():
    for run in Path(program).glob("run*.out"):
        for line in run.read_text().splitlines():
            found = LINE.match(line)
            if found and found[1] == method:
                key = name, int(found[2])
                fastest[key] = min(float(found[3]), fastest.get(key, float("inf")))
rows = ["method,points,seconds"]
rows += [f"{name},{n},{s:.4f}" for (name, n), s in sorted(fastest.items())]
Path("../python/fit_times.csv").write_text("\n".join(rows) + "\n")
print("\n".join(rows))
