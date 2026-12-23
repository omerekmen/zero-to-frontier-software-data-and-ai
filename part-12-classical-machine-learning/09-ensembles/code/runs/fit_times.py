"""The data of the chapter's fit-time chart: 100 trees on one thread, for each n the fastest
of the four runs (each run already the best of up to three calls). The time of ensembles-rs
is its fastest binning plus its fastest fit.

Run from this folder: python fit_times.py (writes ../python/fit_times.csv)
"""

from pathlib import Path

fastest: dict[tuple[str, int], float] = {}


def keep(name: str, n: int, seconds: float) -> None:
    fastest[name, n] = min(seconds, fastest.get((name, n), seconds))


for program in ("timings", "catboost"):
    for run in Path(program).glob("run*.out"):
        lines = run.read_text().splitlines()
        sizes = [int(n.replace(",", "")) for n in lines[1].split()]
        for line in lines[2 : lines.index("")]:
            name, values = line[:26].strip(), line[26:].split()
            for n, text in zip(sizes, values, strict=False):
                keep(name, n, float(text))
for run in Path("ensembles-rs").glob("run*.out"):
    lines = run.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.split()[:1] == ["n"])
    for line in lines[start + 1 :]:
        cells = line.split()
        if cells and cells[0].isdigit():
            keep("binning", int(cells[0]), float(cells[1]))
            keep("fit", int(cells[0]), float(cells[2]))
            if len(cells) > 5:
                keep("ensembles-rs forest", int(cells[0]), float(cells[5]))
rows = ["n,learner,seconds"]
for name in (
    "scikit-learn histogram",
    "XGBoost",
    "LightGBM",
    "CatBoost",
    "random forest",
):
    rows += [
        f"{n},{name},{s:.3f}" for (key, n), s in sorted(fastest.items()) if key == name
    ]
for (key, n), seconds in sorted(fastest.items()):
    if key == "fit":
        rows.append(f"{n},ensembles-rs,{seconds + fastest['binning', n]:.3f}")
rows += [
    f"{n},ensembles-rs forest,{s:.3f}"
    for (key, n), s in sorted(fastest.items())
    if key == "ensembles-rs forest"
]
Path("../python/fit_times.csv").write_text("\n".join(rows) + "\n")
print("\n".join(rows))
