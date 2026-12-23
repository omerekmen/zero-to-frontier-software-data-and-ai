"""The data of the chapter's fit-time chart: depth-10 trees, for each n the fastest of the
four runs (each run already the best of 3 calls) of scikit-learn (timings.py), trees-rs
and linfa-trees (trees-ext). The trees-rs histogram time is the fastest binning plus the
fastest histogram fit.

Run from this folder: python fit_times.py (writes ../python/fit_times.csv)
"""

from pathlib import Path


def fastest(program: str, section: str, columns: list[int]) -> dict[int, list[float]]:
    """{n: [fastest value of each column]} from the table under the line `section`."""
    out: dict[int, list[float]] = {}
    for run in sorted(Path(program).glob("run*.out")):
        inside = False
        for line in run.read_text().splitlines():
            if line.startswith(section):
                inside = True
                continue
            p = line.split()
            if inside and not p:
                inside = False
            if inside and program == "trees-ext" and p[0] == "10":  # depth, n, fit
                vals = [float(p[2])]
                old = out.get(int(p[1]), vals)
                out[int(p[1])] = [min(a, b) for a, b in zip(old, vals, strict=True)]
            elif inside and program != "trees-ext" and p[0].isdigit():
                vals = [float(p[c]) for c in columns]
                old = out.get(int(p[0]), vals)
                out[int(p[0])] = [min(a, b) for a, b in zip(old, vals, strict=True)]
    return out


sk = fastest("timings", "1. Depth-10", [1, 5])  # exact fit, histogram fit
rs = fastest("trees-rs", "Depth-10", [1, 5, 6])  # exact fit, binning, histogram fit
lf = fastest("trees-ext", "linfa-trees, Gini", [])
lines = ["n,learner,seconds"]
for n in sorted(sk):
    lines.append(f"{n},scikit-learn exact,{sk[n][0]:g}")
    lines.append(f"{n},scikit-learn histogram,{sk[n][1]:g}")
    lines.append(f"{n},trees-rs exact,{rs[n][0]:g}")
    lines.append(f"{n},trees-rs histogram,{rs[n][1] + rs[n][2]:g}")
    if n in lf:
        lines.append(f"{n},linfa-trees exact,{lf[n][0]:g}")
Path("../python/fit_times.csv").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
