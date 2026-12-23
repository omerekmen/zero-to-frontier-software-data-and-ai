"""Chapter 2.8, layer 3: NumPy's answers to the same sums as src/bin/accuracy.rs."""

import math

import numpy as np
import polars as pl

x = np.full(10_000_000, 0.1, dtype=np.float32)
exact = float(np.float32(0.1)) * 1e7
s = float(x.sum())
print(f"1. np.sum, float32:  {s:.4f}  error {s - exact:.2e}")
s = math.fsum(x.tolist())
print(f"   math.fsum:        {s:.4f}  error {s - exact:.2e}")
fares = pl.read_csv("data/rides.csv", columns=["fare_eur"])["fare_eur"].to_numpy()
for shift in [0.0, 1e6, 1e9]:
    print(f"2. shift {shift:.0e}: np.var {np.var(fares + shift):.6f}")
