"""Chapter 2.10, layer 4: a loop that does not vectorize, and the GIL."""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import polars as pl
import ridekit
from scipy.signal import lfilter

ALPHA = 0.001


def ema_py(x: list[float], alpha: float) -> list[float]:
    out, prev = [], x[0]
    for v in x:
        prev = alpha * v + (1 - alpha) * prev
        out.append(prev)
    return out


def ema_scipy(x: np.ndarray, alpha: float) -> np.ndarray:
    # The same recurrence as a linear filter; zi makes the first output equal x[0].
    y, _ = lfilter([alpha], [1.0, alpha - 1.0], x, zi=[(1.0 - alpha) * x[0]])
    return np.asarray(y)


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


# 1. The smoothed fare level over time: an exponential moving average of the fares in time order
fares = pl.read_parquet("data/rides.parquet").sort("start")["fare_eur"].to_numpy()
as_list = fares.tolist()
rust, scipy_y, py = (
    ridekit.ema(fares, ALPHA),
    ema_scipy(fares, ALPHA),
    ema_py(as_list, ALPHA),
)
print(f"1. EMA of {fares.size:,} fares, alpha {ALPHA}: last value {rust[-1]:.4f}")
print(
    f"   largest gap to Rust: Python loop {np.abs(np.array(py) - rust).max():.1e}, SciPy {np.abs(scipy_y - rust).max():.1e}"
)
print(f"   Python loop        {best_ms(lambda: ema_py(as_list, ALPHA)):7.1f} ms")
print(f"   SciPy lfilter      {best_ms(lambda: ema_scipy(fares, ALPHA)):7.1f} ms")
print(f"   Rust ridekit.ema   {best_ms(lambda: ridekit.ema(fares, ALPHA)):7.1f} ms")

# 2. Two Python threads, each running Rust on half of a 20-million-value array
big = np.tile(fares, 20)
halves = np.array_split(big, 2)
print(
    f"2. {big.size:,} values; one call on all of it: {best_ms(lambda: ridekit.ema(big, ALPHA)):.0f} ms"
)


def both_halves(pool: ThreadPoolExecutor, release: bool) -> list[np.ndarray]:
    return list(pool.map(lambda h: ridekit.ema(h, ALPHA, release), halves))


with ThreadPoolExecutor(max_workers=2) as pool:
    for release in (False, True):
        ms = best_ms(lambda: both_halves(pool, release))  # noqa: B023 (called at once)
        print(f"   two threads, one half each, release_gil={release}: {ms:.0f} ms")
