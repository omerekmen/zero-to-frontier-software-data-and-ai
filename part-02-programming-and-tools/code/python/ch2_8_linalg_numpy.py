"""Chapter 2.8, layer 2: the NumPy version of the joint tariff model in src/bin/linalg.rs."""

import time

import numpy as np
import polars as pl

df = pl.read_csv("data/rides.csv", columns=["city", "distance_km", "fare_eur"])
# The cities in the order they first appear in the file, as in the Rust program.
cities = ["Madrid", "Porto", "Seville", "Lisbon", "Valencia"]
city = df["city"].to_numpy()
d = df["distance_km"].to_numpy()
y = df["fare_eur"].to_numpy()
onehot = np.stack([(city == c).astype(float) for c in cities], axis=1)
x = np.hstack([onehot, onehot * d[:, None]])
print(f"2. design matrix {x.shape}")

for name, solve in [
    ("normal equations", lambda: np.linalg.solve(x.T @ x, x.T @ y)),
    ("lstsq (SVD)", lambda: np.linalg.lstsq(x, y, rcond=None)[0]),
]:
    best = float("inf")
    for _ in range(3):
        t = time.perf_counter()
        b = solve()
        best = min(best, time.perf_counter() - t)
    print(
        f"   {name:<17} {best * 1e3:4.0f} ms  Madrid base {b[0]:.3f}, per km {b[5]:.4f}"
    )
s = np.linalg.svd(x, compute_uv=False)
print(f"   condition number of X: {s.max() / s.min():.1f}")
