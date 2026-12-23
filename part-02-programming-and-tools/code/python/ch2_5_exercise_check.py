"""Chapter 2.5: checks for the answer sketches to the exercises."""

import csv
import io
import re
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from PIL import Image

rides = pl.read_parquet("data/rides.parquet")

# Exercise 1: the converging loss curve alone, log scale, 200 dpi
steps, losses = [], []
with open("ch2_1_loss.csv") as f:
    for row in csv.DictReader(f):
        if row["learning_rate"] == "0.001":
            steps.append(int(row["step"]))
            losses.append(float(row["loss"]))
fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
ax.plot(steps, losses)
ax.set(yscale="log", xlabel="Step", ylabel="Mean squared error")
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=200)
plt.close(fig)
print("1. PNG size in pixels:", Image.open(buf).size)

# Exercise 2: rides per city, sorted
counts = rides.group_by("city").len().sort("len")
print("2. fewest rides:", counts.row(0), "| most:", counts.row(-1))

# Exercise 3: what ax.bar returns, and recolouring one bar
fig, ax = plt.subplots()
bars = ax.bar(counts["city"], counts["len"])
bars[0].set_color("C3")
print(f"3. {type(bars).__name__} of {len(bars)} {type(bars[0]).__name__} objects")
plt.close(fig)

# Exercise 4: bin rules for ride duration
duration = rides["duration_min"].to_numpy()
for rule in ["sturges", "fd"]:
    edges = np.histogram_bin_edges(duration, bins=rule)
    print(f"4. {rule:<7}: {len(edges) - 1} bins of {edges[1] - edges[0]:.3f} minutes")
fd_counts, _ = np.histogram(duration, bins="fd")
aligned = np.arange(
    duration.min() - 0.05, duration.max() + 0.3, 0.3
)  # edges between 0.1 steps
even_counts, _ = np.histogram(duration, bins=aligned)
print("   FD counts, bins 100-107:", fd_counts[100:108].tolist())
print(
    "   0.3-minute bins aligned to the rounding, bins 30-37:",
    even_counts[30:38].tolist(),
)

# Exercise 5: lie factor of a bar chart cut at 6.0
lisbon, madrid, start = 6.34, 7.08, 6.0
data_change = madrid / lisbon - 1
shown_change = (madrid - start) / (lisbon - start) - 1
print(
    f"5. data change {data_change:.3f}, shown {shown_change:.3f}, lie factor {shown_change / data_change:.1f}"
)

# Exercise 6: a classifier that always predicts the majority class
rng = np.random.default_rng(1)  # the same data as ch2_5_ml.py
w_true = np.zeros(100)
w_true[:5] = [2, -2, 1.5, -1.5, 1]
X = rng.normal(size=(4_060, 100))
y = (rng.random(len(X)) < 1 / (1 + np.exp(-X @ w_true))).astype(float)
yte = y[2_060:]
majority = float(np.mean(y[:60]) >= 0.5)  # decided on the training rows only
pred = np.full_like(yte, majority)
print(
    f"6. majority class in training: {majority:.0f} | test accuracy {np.mean(pred == yte):.4f},"
    f" recall {np.sum((pred == 1) & (yte == 1)) / np.sum(yte == 1):.3f}"
)


# Exercise 7: what differs between two default PDF saves
def pdf_bytes() -> bytes:
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    out = io.BytesIO()
    fig.savefig(out, format="pdf")
    plt.close(fig)
    return out.getvalue()


first = pdf_bytes()
time.sleep(1.1)
second = pdf_bytes()
dates = [re.search(rb"/CreationDate \(([^)]*)\)", b) for b in (first, second)]
print("7. CreationDate entries:", [d.group(1).decode() if d else None for d in dates])

# Exercise 8: SVG size per point, to estimate a million-point file
sizes = {}
x, yv = rides["distance_km"].to_numpy(), rides["fare_eur"].to_numpy()
for n in [25_000, 50_000]:
    fig, ax = plt.subplots(figsize=(5, 4), dpi=100)
    ax.scatter(x[:n], yv[:n], s=1)
    out = io.BytesIO()
    fig.savefig(out, format="svg")
    plt.close(fig)
    sizes[n] = len(out.getvalue())
per_point = (sizes[50_000] - sizes[25_000]) / 25_000
print(
    f"8. {per_point:.0f} bytes per point -> about {per_point * 1e6 / 1e6:.0f} MB for 1,000,000 points"
)
