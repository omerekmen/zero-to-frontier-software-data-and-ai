"""The data of the chapter's chart of large Gaussian processes: seconds and error of every way
to use the diamonds, with the fastest of the four runs.

Run from this folder: python gp_points.py (writes ../python/gp_scale.csv)
"""

import re
from pathlib import Path

LINE = re.compile(
    r"time (exact|all rows), +([\d,]*) ?(\S+) +(\d+\.\d) s +error (\d\.\d+)"
)

best: dict[tuple[str, int], tuple[float, float]] = {}
for run in sorted(Path("gp_scale").glob("run*.out")):
    for way, size, kind, seconds, error in LINE.findall(run.read_text()):
        name = "exact" if way == "exact" else kind
        key = name, int(size.replace(",", "") or 0)
        now = float(seconds), float(error)
        best[key] = min(now, best.get(key, now))
rows = ["method,size,seconds,error"]
rows += [f"{name},{n},{s:.1f},{e:.4f}" for (name, n), (s, e) in best.items()]
Path("../python/gp_scale.csv").write_text("\n".join(rows) + "\n")
print("\n".join(rows))
