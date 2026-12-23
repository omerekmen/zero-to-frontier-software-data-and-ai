"""Chapter 3.4, layer 1: the shape of a distribution, and what the summary numbers hide."""

from collections.abc import Callable

import numpy as np
import polars as pl
from scipy import stats

penguins = pl.read_csv("data/penguins.csv").drop_nulls("flipper_length_mm")
rides = pl.read_parquet(
    "data/rides.parquet", columns=["city", "distance_km", "fare_eur"]
)


def shape(x: np.ndarray) -> str:
    """Mean, median, skewness and excess kurtosis in one line."""
    return (
        f"mean {x.mean():8.2f}  median {np.median(x):8.2f}  "
        f"skew {stats.skew(x):+.2f}  kurtosis {stats.kurtosis(x):+.2f}"
    )


# 1. Flipper length: one hump or several?
flipper = penguins["flipper_length_mm"].to_numpy()
print(f"1. flipper length, all {flipper.size} penguins: {shape(flipper)}")
for (species,), group in penguins.group_by("species", maintain_order=True):
    print(
        f"   {species:<10} {group.height:>3} penguins:  {shape(group['flipper_length_mm'].to_numpy())}"
    )
edges = np.arange(170, 240, 5)
print(
    f"   counts in 5 mm bins from {edges[0]} to {edges[-1]} mm, by species (for the chart):"
)
for (species,), group in penguins.group_by("species", maintain_order=True):
    counts = np.histogram(group["flipper_length_mm"].to_numpy(), bins=edges)[0]
    print(f"   {species:<10} {counts.tolist()}")

# 2. Ride distance: a long right tail
km = rides["distance_km"].to_numpy()
print(f"2. ride distance, {km.size:,} rides: {shape(km)}")
q = np.quantile(km, [0.01, 0.25, 0.5, 0.75, 0.99])
print(
    f"   quantiles 1% {q[0]:.2f}, 25% {q[1]:.2f}, 50% {q[2]:.2f}, 75% {q[3]:.2f}, 99% {q[4]:.2f} km"
)
print(f"   share of rides longer than the mean: {(km > km.mean()).mean():.1%}")
print(f"   log(distance): {shape(np.log(km))}")

# 3. How much one extreme value moves each summary
sample = km[:1000]
# One ride of 400 km: a data error, or a real trip to another city
with_extreme = np.append(sample, 400.0)
SUMMARIES: dict[str, Callable[[np.ndarray], float]] = {
    "mean": lambda x: float(np.mean(x)),
    "median": lambda x: float(np.median(x)),
    "std": lambda x: float(np.std(x)),
    "IQR": lambda x: float(np.subtract(*np.quantile(x, [0.75, 0.25]))),
}
for name, f in SUMMARIES.items():
    print(
        f"3. {name:<6} of 1,000 rides {f(sample):6.3f}; with one 400 km ride added {f(with_extreme):6.3f}"
    )
