"""Chapter 3.8, layer 2: ten million rides: file formats, pushdown, partitions, partial results."""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow.parquet as pq  # type: ignore[import-untyped]

BIG = Path("data/big")
shutil.rmtree(BIG, ignore_errors=True)
BIG.mkdir(parents=True)

# Ten copies of the 1 million rides, each moved 90 days later: January 2026 to June 2028
one = pl.read_parquet("data/rides.parquet")
big = pl.concat(
    one.with_columns(
        ride_id=pl.col("ride_id") + k * 1_000_000,
        start=pl.col("start") + pl.duration(days=90 * k),
    )
    for k in range(10)
).sort("start")
big.write_csv(BIG / "rides.csv")
big.write_parquet(BIG / "rides.parquet", row_group_size=100_000)
shuffled = big.sample(fraction=1.0, shuffle=True, seed=1)
shuffled.write_parquet(BIG / "shuffled.parquet", row_group_size=100_000)
big.with_columns(
    year=pl.col("start").dt.year(), month=pl.col("start").dt.month()
).write_parquet(BIG / "parts", partition_by=["year", "month", "city"])
files = sorted((BIG / "parts").rglob("*.parquet"))
del big, shuffled

print(f"1. {len(one) * 10:,} rides; files on disk:")
for name in ["rides.csv", "rides.parquet"]:
    print(f"   {name:<36} {(BIG / name).stat().st_size / 1e6:7.0f} MB")
size = sum(f.stat().st_size for f in files) / 1e6
print(f"   parts/year=.../month=.../city=...    {size:7.0f} MB in {len(files)} files")

# 2. One question, asked seven ways, each in a fresh Python process
CSV, PARQUET = f'"{BIG}/rides.csv"', f'"{BIG}/rides.parquet"'
Q = '.group_by("city").agg(rides=pl.len(), fare=pl.col("fare_eur").mean())'
IN_2027 = '.filter(pl.col("start").dt.year() == 2027)' + Q
SQL = (
    "SELECT city, count(*) AS rides, avg(fare_eur) AS fare "
    f"FROM '{BIG}/rides.parquet' WHERE year(start) = 2027 GROUP BY city"
)
WAYS = {
    "CSV, read all, then query": f"pl.read_csv({CSV}, try_parse_dates=True){IN_2027}",
    "CSV, lazy scan": f"pl.scan_csv({CSV}, try_parse_dates=True){IN_2027}.collect()",
    "Parquet, read all, then query": f"pl.read_parquet({PARQUET}){IN_2027}",
    "Parquet, lazy scan": f"pl.scan_parquet({PARQUET}){IN_2027}.collect()",
    "Parquet, lazy, streaming engine": (
        f'pl.scan_parquet({PARQUET}){IN_2027}.collect(engine="streaming")'
    ),
    "Parquet, DuckDB SQL": f'pl.from_arrow(duckdb.sql("{SQL}").arrow())',
    "partitioned Parquet, lazy scan": (
        f'pl.scan_parquet("{BIG}/parts", hive_partitioning=True)'
        f'.filter(pl.col("year") == 2027){Q}.collect()'
    ),
}
CHILD = r"""
import re, time
from pathlib import Path
import duckdb, polars as pl
t0 = time.perf_counter()
out = {expr}
sec = time.perf_counter() - t0
status = Path("/proc/self/status").read_text()
mb = int(re.search(r"VmHWM:\s+(\d+)", status).group(1)) / 1024  # peak resident memory
madrid = out.filter(pl.col("city") == "Madrid")["fare"][0]
print(sec, mb, out["rides"].sum(), round(madrid, 6))
"""


def child(expr: str) -> list[str]:
    code = CHILD.format(expr=expr)
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, check=True)
    return run.stdout.decode().split()


idle = child('pl.DataFrame({"city": ["Madrid"], "rides": [0], "fare": [0.0]})')
print("2. rides in 2027 and their average fare, per city; peak memory includes")
print(f"   {float(idle[1]):.0f} MB for Python with Polars and DuckDB loaded")
print("   way                              seconds  peak MB   rides 2027  Madrid fare")
for way, expr in WAYS.items():
    sec, mb, rides, madrid = child(expr)
    print(f"   {way:<32} {float(sec):7.2f} {float(mb):8.0f} {int(rides):12,}  {madrid}")

# 3. Statistics inside a Parquet file let a reader skip row groups it does not need
print("3. row groups whose minimum and maximum start allow rides from 2027:")
for name in ["rides.parquet", "shuffled.parquet"]:
    meta = pq.ParquetFile(BIG / name).metadata
    col = meta.schema.names.index("start")
    groups = [
        meta.row_group(i).column(col).statistics for i in range(meta.num_row_groups)
    ]
    need = sum(g.max.year >= 2027 and g.min.year <= 2027 for g in groups)
    print(f"   {name:<17} {need:3d} of {meta.num_row_groups}")

# 4. Partial results per file, then combined: what 150 machines of a cluster would do
counts, sums, means, medians, hists = [], [], [], [], []
for f in files:
    fare = pl.read_parquet(f, columns=["fare_eur"])["fare_eur"].to_numpy()
    counts.append(len(fare))
    sums.append(fare.sum())
    means.append(fare.mean())
    medians.append(np.median(fare))
    tenths = np.round(fare * 10).astype(np.int64)  # 10-cent bins
    hists.append(np.bincount(tenths, minlength=5000))
n = sum(counts)
hist_median = np.searchsorted(np.cumsum(np.sum(hists, axis=0)), n / 2) / 10
everything = pl.read_parquet(BIG / "rides.parquet", columns=["fare_eur"])
exact = everything["fare_eur"].to_numpy()
print("4. the fare of all rides, from partial results of the 150 files:")
print("            exact    combined correctly          combined naively")
print(
    f"   mean   {exact.mean():7.4f}   {sum(sums) / n:7.4f} (sums / counts)"
    f"       {np.mean(means):7.4f} (mean of means)"
)
print(
    f"   median {np.median(exact):7.4f}   {hist_median:7.4f} (10-cent histogram)"
    f"   {np.median(medians):7.4f} (median of medians)"
)
