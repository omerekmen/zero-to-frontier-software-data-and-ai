"""The numbers behind the picture of chapter 0.10: how late do the last 200 riders arrive,
with the old rule, with the model, and with the best line that exists? Run tour.py first."""

from pathlib import Path

import duckdb
import numpy as np

import pipeline

warehouse = duckdb.connect("data/warehouse.duckdb", read_only=True)
_, late = pipeline.train(warehouse)
edges = np.arange(-15, 40, 5)
rule, model = (np.histogram(gap, edges)[0] for gap in late.values())
rows = [f"{a},{b},{c}" for a, b, c in zip(edges[:-1], rule, model, strict=True)]
Path("late.csv").write_text("\n".join(["late,rule,model", *rows]) + "\n")

query = "SELECT km, minutes FROM fact_ride ORDER BY ride DESC LIMIT 200"
km, minutes = np.array(warehouse.execute(query).fetchall()).T
late["4 + 3 km"] = minutes - (4 + 3 * km)  # the rule in tour.py, without its chance
for name, gap in late.items():
    off, near = np.abs(gap).mean(), np.mean(np.abs(gap) <= 5)
    print(f"{name:8} off by {off:4.1f} minutes, late by {gap.mean():4.1f}", end="")
    print(f", from {gap.min():5.1f} to {gap.max():4.1f}; {near:.0%} within 5 minutes")
