"""Chapter 2.10: checks for the exercises, using the module ridekit_exercises.

The module is built from rust/ch2_10_exercises with maturin, like ridekit.
"""

import multiprocessing
import pickle
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl
import ridekit
import ridekit_exercises as rx  # type: ignore[import-untyped]


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


def stats_of(chunk: np.ndarray) -> rx.RunningStats:
    s = rx.RunningStats()
    s.extend(chunk)
    return s  # pickled on its way back to the parent process


def main() -> None:
    rides = pl.read_parquet("data/rides.parquet").sort("start")
    cities, fares = rides["city"].to_list(), rides["fare_eur"].to_numpy()

    # L3.1 Counting cities: Rust from a list, Python's Counter, Polars
    same = rx.count_by_city(cities) == dict(Counter(cities))
    print(
        f"1. count_by_city agrees with Counter: {same}; Madrid {rx.count_by_city(cities)['Madrid']:,}"
    )
    print(
        f"   best of 5: Rust {best_ms(lambda: rx.count_by_city(cities)):.0f} ms, Counter {best_ms(lambda: Counter(cities)):.0f} ms, Polars value_counts {best_ms(lambda: rides['city'].value_counts()):.1f} ms"
    )

    # L3.2 A panic in Rust
    try:
        rx.fare_unchecked(7, 1.0)
    except Exception:  # noqa: BLE001 (showing that this does not catch it)
        print("2. caught by except Exception")
    except BaseException as err:  # noqa: BLE001
        names = [k.__name__ for k in type(err).__mro__]
        print(f"2. {type(err).__module__}.{type(err).__name__}: {err}; classes {names}")

    # L4.3 Moving averages of 20 rows: one Python call per row, or one call with rows in parallel
    rows = np.tile(fares, (20, 1))
    reference = ridekit.ema(rows[7], 0.001)
    same = all(
        np.array_equal(f(rows, 0.001)[7], reference)
        for f in (rx.ema_rows_collect, rx.ema_rows)
    )
    loop = best_ms(lambda: [ridekit.ema(r, 0.001) for r in rows])
    collect = best_ms(lambda: rx.ema_rows_collect(rows, 0.001))
    par = best_ms(lambda: rx.ema_rows(rows, 0.001))
    print(f"3. 20 rows of 1,000,000, row 7 the same in all three: {same}")
    print(
        f"   one call per row {loop:.0f} ms, ema_rows_collect {collect:.0f} ms, ema_rows {par:.0f} ms"
    )

    # L4.4 Pickling, and statistics computed in worker processes
    try:
        pickle.dumps(ridekit.RunningStats())
    except TypeError as err:
        print(f"4. ridekit.RunningStats: TypeError: {err}")
    s = stats_of(fares)
    blob = pickle.dumps(s)
    back = pickle.loads(blob)
    print(
        f"   ridekit_exercises.RunningStats: {len(blob)} bytes pickled, same count and mean: {(back.count, back.mean) == (s.count, s.mean)}"
    )
    ctx = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=2, mp_context=ctx) as pool:
        parts = list(pool.map(stats_of, np.array_split(fares, 4)))
    print(
        f"   four chunks in two processes: counts {[p.count for p in parts]}, total {sum(p.count for p in parts):,}"
    )

    # L5.5 A whole table in one argument
    table_fares = pl.Series(rx.fare_table(rides.select("city", "distance_km")))
    column_fares = pl.Series(ridekit.fare_arrow(rides["city"], rides["distance_km"]))
    arrow_fares = pl.Series(rx.fare_table(rides.to_arrow()))
    print(
        f"5. fare_table on a Polars DataFrame equals fare_arrow: {table_fares.equals(column_fares)}; on a PyArrow table: {arrow_fares.equals(column_fares)}"
    )

    # L5.6 What releasing the GIL costs on a tiny input
    tiny = np.ones(10)
    n = 200_000
    for release in (False, True):
        ms = best_ms(lambda: [ridekit.ema(tiny, 0.5, release) for _ in range(n)])  # noqa: B023
        print(
            f"6. ema on 10 values, release_gil={release}: {ms * 1e6 / n:.0f} ns per call"
        )


if __name__ == "__main__":
    main()
