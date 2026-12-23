"""Chapter 2.10, layer 5: a Rust class used from Python."""

import time
from collections.abc import Callable

import numpy as np
import polars as pl
from ridekit import RunningStats

rides = pl.read_parquet("data/rides.parquet").sort("start")
fares = rides["fare_eur"].to_numpy()
card = (rides["payment"] == "card").to_numpy()

# 1. A stream: the fares arrive in chunks of 100,000, in time order
stats = RunningStats()
for chunk in np.array_split(fares, 10):
    stats.extend(chunk)
print(f"1. {stats}")
print(
    f"   NumPy on all at once: mean {fares.mean():.4f}, variance {fares.var(ddof=1):.4f}"
)

# 2. Two streams kept apart, then merged
by_card, by_cash = RunningStats(), RunningStats()
by_card.extend(fares[card])
by_cash.extend(fares[~card])
print(
    f"2. card {by_card.count:,} rides, mean {by_card.mean:.4f}; cash {by_cash.count:,}, mean {by_cash.mean:.4f}"
)
by_card.merge(by_cash)
print(f"   merged: {by_card}")
print(
    f"   gaps to step 1: mean {abs(by_card.mean - stats.mean):.1e}, variance {abs(by_card.variance - stats.variance):.1e}"
)

# 3. One value per call against one array per call
one = RunningStats()
t = time.perf_counter()
for x in fares.tolist():
    one.push(x)
per_value = (time.perf_counter() - t) * 1e3
whole = RunningStats()
t = time.perf_counter()
whole.extend(fares)
per_array = (time.perf_counter() - t) * 1e3
print(
    f"3. push() per value: {per_value:.0f} ms; extend() once: {per_array:.1f} ms; same mean: {one.mean == whole.mean}"
)

# 4. What Python may and may not do with it
attempts: list[tuple[str, Callable[[], object]]] = [
    ("stats.count = 0", lambda: setattr(stats, "count", 0)),
    ("stats.merge(stats)", lambda: stats.merge(stats)),
    ("stats.extend([1.0, 2.0])", lambda: stats.extend([1.0, 2.0])),  # type: ignore[arg-type]
]
for code, attempt in attempts:
    try:
        attempt()
    except (AttributeError, RuntimeError, TypeError) as err:
        print(f"4. {code}: {type(err).__name__}: {err}")
