"""Chapter 2.7: the same parse-and-aggregate task as rides.rs, in plain Python."""

import csv
import time
from collections import defaultdict

t0 = time.perf_counter()
rides = []
with open("data/rides.csv", newline="") as f:
    reader = csv.reader(f)
    next(reader)  # header
    for row in reader:
        rating = int(row[7]) if row[7] else None
        rides.append(
            (int(row[0]), row[1], float(row[3]), float(row[5]), row[6], rating)
        )
parse_s = time.perf_counter() - t0

t0 = time.perf_counter()
sums: defaultdict[str, list[float]] = defaultdict(lambda: [0.0, 0])
for ride in rides:
    s = sums[ride[1]]  # the city
    s[0] += ride[3]  # the fare
    s[1] += 1
agg_ms = (time.perf_counter() - t0) * 1000
print(f"1. parsed {len(rides)} rides in {parse_s:.2f} s")
for city in sorted(sums):
    total, n = sums[city]
    print(f"2. {city:<9} {int(n):>7} rides, mean fare {total / n:.2f}")
print(f"   aggregation took {agg_ms:.1f} ms")
