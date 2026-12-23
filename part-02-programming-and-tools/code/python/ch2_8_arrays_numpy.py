"""Chapter 2.8, layer 1: the NumPy version of src/bin/arrays.rs, to check the numbers."""

import time
from collections.abc import Callable
from typing import Any

import numpy as np
import polars as pl


def best_ms(reps: int, f: Callable[[], Any]) -> tuple[float, Any]:
    best, out = float("inf"), None
    for _ in range(reps):
        t = time.perf_counter()
        out = f()
        best = min(best, (time.perf_counter() - t) * 1e3)
    return best, out


def standardize(x: np.ndarray) -> np.ndarray:
    return (x - x.mean(axis=0)) / x.std(axis=0)


df = pl.read_csv(
    "data/rides.csv", columns=["city", "distance_km", "duration_min", "fare_eur"]
)
x = df.select("distance_km", "duration_min", "fare_eur").to_numpy()
print(f"6. {x.shape} array, C-contiguous: {x.flags.c_contiguous}")
print(f"   mean {np.round(x.mean(axis=0), 4)}")
print(f"   std  {np.round(x.std(axis=0), 4)}")
ms, z = best_ms(5, lambda: standardize(x))
print(f"7. standardized in {ms:.1f} ms (the column-major array Polars returned)")
xc = np.ascontiguousarray(x)
ms, zc = best_ms(5, lambda: standardize(xc))
print(
    f"   row-major copy: standardized in {ms:.1f} ms, max difference {abs(zc - z).max():.0e}"
)
n = len(z)
ms, corr = best_ms(5, lambda: z.T @ z / n)
print(f"8. correlation matrix in {ms:.1f} ms:\n{np.round(corr, 4)}")
madrid = x[df["city"].to_numpy() == "Madrid"]
print(f"9. Madrid: {len(madrid)} rides, mean fare {madrid[:, 2].mean():.4f}")
