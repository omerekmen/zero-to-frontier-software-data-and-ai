"""Chapter 2.2: reading and writing files with pathlib, csv and json."""

import csv
import json
import tempfile
from pathlib import Path

rows = [
    {"sepal_length": 5.1, "petal_length": 1.4, "species": "setosa"},
    {"sepal_length": 4.9, "petal_length": 1.4, "species": "setosa"},
    {"sepal_length": 7.0, "petal_length": 4.7, "species": "versicolor"},
    {"sepal_length": 6.4, "petal_length": 4.5, "species": "versicolor"},
    {"sepal_length": 6.3, "petal_length": 6.0, "species": "virginica"},
    {"sepal_length": 5.8, "petal_length": 5.1, "species": "virginica"},
]

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / "project"
    (folder / "data").mkdir(parents=True)  # / joins path parts on any system

    # 1. Write a CSV file; `with` closes it even if an error happens
    csv_path = folder / "data" / "iris_sample.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["sepal_length", "petal_length", "species"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print("1. Wrote", csv_path.relative_to(tmp), f"({csv_path.stat().st_size} bytes)")
    print("   first two lines:", csv_path.read_text(encoding="utf-8").splitlines()[:2])

    # 2. Read it back: every field comes back as text
    with csv_path.open(newline="", encoding="utf-8") as f:
        loaded = list(csv.DictReader(f))
    print("2. Read", len(loaded), "rows; first row:", loaded[0])

    # 3. Convert and summarise: mean petal length per species
    totals: dict[str, list[float]] = {}
    for r in loaded:
        totals.setdefault(r["species"], []).append(float(r["petal_length"]))
    means = {species: sum(v) / len(v) for species, v in totals.items()}
    print("3. Mean petal length:", {k: round(v, 2) for k, v in means.items()})

    # 4. Save settings and results as JSON, then load them again
    run = {"model": "nearest-mean", "features": ["petal_length"], "means": means}
    json_path = folder / "run.json"
    json_path.write_text(json.dumps(run, indent=2), encoding="utf-8")
    again = json.loads(json_path.read_text(encoding="utf-8"))
    print("4. JSON round trip equal:", again == run)
    print("   keys:", list(again))

    # 5. Find files by pattern, and take paths apart
    print("5. Files under project/:")
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            print(
                f"   {p.relative_to(folder)!s:<22} stem={p.stem:<12} suffix={p.suffix}"
            )
