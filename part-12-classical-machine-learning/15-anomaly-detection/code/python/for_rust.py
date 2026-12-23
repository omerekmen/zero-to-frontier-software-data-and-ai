"""Writes data for the Rust programs, and what Python found, so that both can be compared."""

import numpy as np

import data
import forest
from stream import surprise
from thresholds import alarms, beyond, p_values, pareto

folder = data.FOLDER / "rust"
folder.mkdir(parents=True, exist_ok=True)
for name in ("6_cardio", "32_shuttle", "38_thyroid"):
    x, strange = data.table(name)
    data.standardize(x).astype("<f4").tofile(folder / f"{name}.rows")
    strange.astype("u1").tofile(folder / f"{name}.labels")
    print(
        f"{name}: {x.shape[0]:,} rows, {x.shape[1]} columns, {strange.sum()} anomalies"
    )

x, fraud = data.table("13_fraud", limit=None)
half = len(x) // 2
data.standardize(x[:half]).astype("<f4").tofile(folder / "fraud_known.rows")
data.standardize(x[half:], x[:half]).astype("<f4").tofile(folder / "fraud_new.rows")
fraud[half:].astype("u1").tofile(folder / "fraud_new.labels")
print(
    f"13_fraud: {half:,} known rows and {len(x) - half:,} new ones, {x.shape[1]} columns"
)

taxis = data.taxis()["value"].to_numpy(float)
taxis.astype("<f8").tofile(folder / "taxis.values")
surprise(taxis, 8).astype("<f8").tofile(folder / "taxis.surprise")

rng = np.random.default_rng(0)
scores, batch = rng.exponential(size=10_000), rng.exponential(size=1000)
batch[:50] += 6
p = p_values(scores, batch)
shape, scale = pareto(scores[scores > 2] - 2)
np.concatenate([scores, batch]).astype("<f8").tofile(folder / "scores.values")
answers = [p.sum(), alarms(p, 0.1).sum(), shape, scale, beyond(scores, 1e-5)]
answers += [forest.usual(256)]
np.array(answers).astype("<f8").tofile(folder / "answers.values")
print(
    "sum of p-values, alarms, shape, scale, threshold, usual depth:",
    np.round(answers, 6),
)
