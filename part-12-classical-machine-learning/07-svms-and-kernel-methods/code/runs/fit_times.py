"""The data of the chapter's fit-time chart: for each n, the fastest of the four runs of
timings.py (each run already the best of 3 calls).

Run from this folder: python fit_times.py (writes ../python/fit_times.csv)
"""

from pathlib import Path

rows: dict[int, list[float]] = {}
for run in sorted(Path("timings").glob("run*.out")):
    for line in run.read_text().splitlines():
        p = line.split()
        if len(p) == 10 and p[0].isdigit() and int(p[0]) >= 1000:
            # n, fit, predict, SVs, acc, linear fit, acc, Nystroem fit, predict, acc
            vals = [float(p[1]), float(p[5]), float(p[7]), float(p[2]), float(p[8])]
            old = rows.get(int(p[0]), vals)
            rows[int(p[0])] = [min(a, b) for a, b in zip(old, vals, strict=True)]

lines = ["n,svc_fit,linear_fit,nystroem_fit,svc_predict,nystroem_predict"]
lines += [f"{n}," + ",".join(f"{x:g}" for x in v) for n, v in sorted(rows.items())]
Path("../python/fit_times.csv").write_text("\n".join(lines) + "\n")
