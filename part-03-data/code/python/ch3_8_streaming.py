"""Chapter 3.8, layer 4: a stream of ride events: event time, windows, watermarks, late events."""

import heapq
import time
from collections import Counter, defaultdict

import numpy as np
import polars as pl

WINDOW = 15 * 60  # 15-minute windows, in seconds
CITIES = ["Lisbon", "Madrid", "Porto", "Seville", "Valencia"]
Key = tuple[int, int]  # (window start, city)
Event = tuple[int, int, int, int]  # (arrival, event time, city, fare in cents)
Results = dict[Key, tuple[int, int, int]]  # rides, fare in cents, arrival when emitted

# Each ride sends an event when it ends; most arrive within seconds, some phones are offline
rng = np.random.default_rng(8)
rides = pl.read_parquet("data/rides.parquet")
seconds_in = pl.col("start").dt.epoch("s") - pl.datetime(2026, 1, 1).dt.epoch("s")
ride_end = seconds_in + (pl.col("duration_min") * 60).round().cast(pl.Int64)
end = rides.select(ride_end).to_series().to_numpy()  # seconds since 1 January
offline = rng.random(len(end)) < 0.03
delay = np.where(
    offline,
    rng.integers(60, 3 * 3600, len(end)),
    rng.exponential(10, len(end)).astype(np.int64),
)
events = pl.DataFrame(
    {
        "arrival": end + delay,
        "event": end,
        "city": rides["city"].replace_strict(CITIES, range(5)),
        "cents": np.round(rides["fare_eur"].to_numpy() * 100).astype(np.int64),
    }
).sort("arrival", "event")
events.write_csv("data/events.csv")
stream: list[Event] = list(events.iter_rows())  # in the order they arrive
print(f"1. {len(stream):,} ride events; delay from event to arrival:")
p99 = np.quantile(delay, 0.99)
print(f"   median {np.median(delay):.0f} s, 99th percentile {p99:.0f} s,")
print(f"   over a minute for {np.mean(delay >= 60):.1%} of events")

# The batch answer: everything known, windows by event time
truth: dict[Key, tuple[int, int]] = {}
for (start, city), group in events.group_by(pl.col("event") // WINDOW * WINDOW, "city"):
    truth[int(start), int(city)] = (group.height, int(group["cents"].sum()))


def run(stream: list[Event], allowed: int) -> tuple[Results, int]:
    """Event-time windows closed by a watermark; returns results with their emit time."""
    open_: dict[int, dict[int, list[int]]] = defaultdict(dict)
    starts: list[int] = []  # heap of open window starts
    results: Results = {}
    watermark, late = -(10**12), 0
    for arrival, t, city, cents in stream:
        start = t - t % WINDOW
        if start + WINDOW <= watermark:  # its window has been closed already
            late += 1
            continue
        if start not in open_:
            heapq.heappush(starts, start)
        acc = open_[start].setdefault(city, [0, 0])
        acc[0] += 1
        acc[1] += cents
        watermark = max(watermark, t - allowed)  # "nothing older than this will come"
        while starts and starts[0] + WINDOW <= watermark:
            done = heapq.heappop(starts)
            for c, (n, total) in open_.pop(done).items():
                results[done, c] = (n, total, arrival)
    for done in starts:  # the stream ends: flush what is left
        for c, (n, total) in open_.pop(done).items():
            results[done, c] = (n, total, stream[-1][0])
    return results, late


def score(results: Results) -> tuple[float, float]:
    right = sum(results.get(k, (0, 0, 0))[:2] == v for k, v in truth.items())
    waits = [emit - (start + WINDOW) for (start, _), (_, _, emit) in results.items()]
    return right / len(truth), float(np.median(waits))


print("2. 15-minute windows per city (rides, fares), against the batch answer:")
print("   allowed delay   late, dropped   windows exactly right   median wait")
seconds = []
for allowed in [0, 10, 60, 300, 1800, 3 * 3600]:
    t0 = time.perf_counter()
    results, late = run(stream, allowed)
    seconds.append(time.perf_counter() - t0)
    right, wait = score(results)
    label = f"{allowed // 60} min" if allowed >= 60 else f"{allowed} s"
    print(f"   {label:<15} {late / len(stream):12.2%} {right:20.1%} {wait:12.0f} s")

# Windows by arrival time instead: no waiting, but rides are counted in the wrong window
by_arrival = Counter((a - a % WINDOW, c) for a, _, c, _ in stream)
right = sum(by_arrival[k] == v[0] for k, v in truth.items()) / len(truth)
print(f"   by arrival time: windows with the right number of rides {right:.1%}")
per_pass = float(np.mean(seconds))
millions = len(stream) / per_pass / 1e6
print(f"3. Python: {per_pass:.2f} s per pass, {millions:.1f} million events per second")
