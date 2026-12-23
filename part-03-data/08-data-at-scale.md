# 3.8 Data at scale

[Contents](../README.md) · [Part III](README.md) · [← 3.7 Labeling and annotation](07-labeling-and-annotation.md) · [3.9 Data responsibility →](09-data-responsibility.md) · [Code](code/)

Until now the data fitted in one file and one machine's memory, and a script run once gave the answer. Data in production is different. It arrives every day from several sources, sometimes late and sometimes wrong. It outgrows memory, several jobs write to it at once, and a model trained on it may have to be explained months later. So data at scale is less about size than about a handful of habits. Work has to run again and again safely, and queries should read only what they need. Tables should change without losing their history. Results must keep up with events that never stop arriving, every delivery should be checked before it is used, and a training set should be rebuildable exactly as a model saw it.

This chapter builds each of these in miniature, from the rides of chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md), grown to ten million and replayed as daily files and as a stream of events. The miniatures are small enough to read in full and to measure. Each one names the production systems that do the same job, from workflow schedulers, Parquet and DuckDB, through Delta Lake and Apache Iceberg, to stream processors, data validation libraries and feature stores. The ideas carry over; the tools change every few years.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| Pipelines that can run again | L3 | You turn scripts and notebooks into jobs that run every day |
| Bigger than memory | L3 | Your data no longer fits in memory, or your queries are slow |
| Warehouses and lakehouses | L4 | You decide where and how an organization keeps its tables |
| Batch and streaming | L4 | Results are needed minutes after the events happen |
| Data quality checks | L4 | Data reaches your models without anyone looking at it first |
| Point in time, lineage and versions | L5 | You must be able to say exactly what a model learned from |

An L3 reader can stop after the second layer, the summary and the L3 exercises.

## Prerequisites

You need chapter [3.2](02-getting-and-storing-data.md) for file formats, Parquet, SQL and DuckDB, and chapter [3.3](03-cleaning-data.md) for cleaning rules. Chapter [3.6](06-splitting-and-validation.md) covers leakage and time-based splits, and the last layer here finishes what its leakage layer started. Chapter [3.7](07-labeling-and-annotation.md) covers labels and their versions. You also need hash functions, which chapter [3.6](06-splitting-and-validation.md) used to split data by key, and enough Rust to read a HashMap and a BinaryHeap. Two ideas from distributed systems, atomic commits and watermarks, are explained here as far as they are needed.

The programs were run with Python 3.15.2, Polars 2.2.0, DuckDB 2.0.1, PyArrow 26.0.1, NumPy 2.5.5 and scikit-learn 1.10.0, and with Rust 1.100.1 and no external crates. The machine was a Linux machine with 2 cores and 7 GB of memory. The Python programs run from the python folder after make\_rides.py. The second layer writes about 1 GB to data/big. The third and last layers import the small table format in ch3\_8\_table.py.

## [L3] Pipelines that can run again

A pipeline is a chain of steps, each reading what earlier steps wrote. Here the source system drops one CSV file of rides per day. A clean step turns each file into Parquet, a daily step sums each day per city, and a features step computes a 7-day rolling revenue from all the daily sums. Once a pipeline runs every day, it is rerun constantly: for new days, for files that were sent again, after a crash, after a change of code. Three properties make that safe. A step should be deterministic, so the same inputs always give the same output. It should be idempotent, so running it twice has the same effect as running it once. And the pipeline should be incremental, so only what changed is done again.

The runner below decides what to rerun from a fingerprint of each step: a hash of the step's code and of the contents of its inputs, stored beside the output. If neither has changed, the output is still right and the step is skipped. The work is split into partitions, one per day, so a new or corrected day reruns one partition rather than all of them. Every output is written to a temporary file and then renamed into place, so no reader ever sees half a file.

```python
"""Chapter 3.8, layer 1: a pipeline that knows what to rerun: content hashes, partitions, safe retries."""

import hashlib
import inspect
import json
import os
import shutil
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import polars as pl

ROOT = Path("data/pipeline")
LANDING = ROOT / "landing"  # where the source system drops one CSV per day
Step = Callable[[list[Path]], pl.DataFrame]


def digest(*parts: bytes) -> str:
    h = hashlib.sha256()
    for part in parts:
        h.update(hashlib.sha256(part).digest())
    return h.hexdigest()[:16]


def write_atomic(df: pl.DataFrame, path: Path) -> None:
    """Write to a temporary file, then rename it: nobody ever sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.write_parquet(tmp)
    os.replace(tmp, path)


class Runner:
    """Reruns a step only when its code or the contents of its inputs have changed."""

    def __init__(self, root: Path) -> None:
        self.state_file = root / "state.json"
        self.state = (
            json.loads(self.state_file.read_text()) if self.state_file.exists() else {}
        )
        self.ran: Counter[str] = Counter()

    def step(self, name: str, fn: Step, inputs: list[Path], output: Path) -> None:
        key = digest(inspect.getsource(fn).encode(), *(p.read_bytes() for p in inputs))
        if self.state.get(str(output)) == key and output.exists():
            return
        write_atomic(fn(inputs), output)
        self.state[str(output)] = key
        self.ran[name] += 1

    def save(self) -> None:
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=0, sort_keys=True))
        os.replace(tmp, self.state_file)


def clean(srcs: list[Path]) -> pl.DataFrame:
    return (
        pl.read_csv(srcs[0], try_parse_dates=True)
        .filter(pl.col("distance_km") > 0, pl.col("fare_eur").is_not_null())
        .unique("ride_id", keep="first", maintain_order=True)
    )


# A new cleaning rule: rides over 35 km are errors
def clean_v2(srcs: list[Path]) -> pl.DataFrame:
    return (
        pl.read_csv(srcs[0], try_parse_dates=True)
        .filter(pl.col("distance_km").is_between(0, 35, closed="right"))
        .filter(pl.col("fare_eur").is_not_null())
        .unique("ride_id", keep="first", maintain_order=True)
    )


def daily(srcs: list[Path]) -> pl.DataFrame:
    return (
        pl.read_parquet(srcs[0])
        .group_by("city")
        .agg(
            day=pl.col("start").dt.date().first(),
            rides=pl.len(),
            revenue=pl.col("fare_eur").sum().round(2),
            rating=pl.col("rating").mean(),
        )
        .sort("city")
    )


def features(srcs: list[Path]) -> pl.DataFrame:
    return (
        pl.concat([pl.read_parquet(p) for p in srcs])
        .sort("city", "day")
        .with_columns(revenue_7d=pl.col("revenue").rolling_sum(7).over("city"))
    )


def run_pipeline(clean_fn: Step = clean) -> tuple[Counter[str], float]:
    t0 = time.perf_counter()
    runner = Runner(ROOT)
    days = sorted(p.stem for p in LANDING.glob("*.csv"))
    for day in days:
        cleaned = ROOT / "clean" / f"{day}.parquet"
        runner.step("clean", clean_fn, [LANDING / f"{day}.csv"], cleaned)
        runner.step("daily", daily, [cleaned], ROOT / "daily" / f"{day}.parquet")
    daily_files = [ROOT / "daily" / f"{day}.parquet" for day in days]
    runner.step("features", features, daily_files, ROOT / "features.parquet")
    runner.save()
    return runner.ran, time.perf_counter() - t0


def deliver(rides: pl.DataFrame, first: int, last: int) -> None:
    """The source system drops days first..last (counted from 1 January) as CSV files."""
    for d in range(first, last + 1):
        day = rides.filter(pl.col("start").dt.ordinal_day() == d)
        day.write_csv(LANDING / f"{day['start'][0]:%Y-%m-%d}.csv")


def show(what: str, fn: Step = clean) -> None:
    ran, sec = run_pipeline(fn)
    steps = f"{ran['clean']:4d}{ran['daily']:4d}{ran['features']:3d}"
    print(f"   {what:<34}{steps}{sec:8.2f} s")


shutil.rmtree(ROOT, ignore_errors=True)
LANDING.mkdir(parents=True)
rides = pl.read_parquet("data/rides.parquet").sort("start")

print("1. runs of the pipeline: steps rerun (clean, daily, features) and seconds")
deliver(rides, 1, 60)
show("days 1-60 delivered")
show("nothing changed")
deliver(rides, 61, 62)
show("days 61-62 delivered")
fixed = LANDING / "2026-01-10.csv"
day10 = pl.read_csv(fixed, try_parse_dates=True)
first_row = pl.int_range(pl.len()) == 0
day10.with_columns(
    fare_eur=pl.when(first_row).then(9.99).otherwise("fare_eur")
).write_csv(fixed)
show("day 10 re-sent with one fare fixed")
fixed.write_bytes(fixed.read_bytes())  # same contents, new modification time
show("day 10 re-sent unchanged")
show("new cleaning rule (over 35 km)", clean_v2)

# 2. Delete everything but the landing files, and run again
kept = digest((ROOT / "features.parquet").read_bytes())
for folder in ["clean", "daily"]:
    shutil.rmtree(ROOT / folder)
(ROOT / "features.parquet").unlink()
(ROOT / "state.json").unlink()
run_pipeline(clean_v2)
again = digest((ROOT / "features.parquet").read_bytes())
print(f"2. features after all the runs {kept}, rebuilt from scratch {again}")

print("3. a job crashes after 31 of 62 days, and is retried from the start:")
days = sorted(LANDING.glob("*.csv"))
for mode in ["append to one table", "overwrite day partitions"]:
    out = ROOT / "retry"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    for attempt in [1, 2]:
        for i, src in enumerate(days):
            if attempt == 1 and i == 31:
                break  # the crash
            part = clean([src])
            if mode == "append to one table":
                part.write_parquet(out / f"part-{attempt}-{i:03d}.parquet")
            else:
                write_atomic(part, out / f"{src.stem}.parquet")
    table = pl.read_parquet(out / "*.parquet")
    dupes = table.height - table["ride_id"].n_unique()
    print(f"   {mode:<25} {table.height:,} rows, {dupes:,} of them duplicates")
```

Output (`python3 ch3_8_pipeline.py`, the fourth of four runs):

```text
1. runs of the pipeline: steps rerun (clean, daily, features) and seconds
   days 1-60 delivered                 60  60  1    1.24 s
   nothing changed                      0   0  0    0.05 s
   days 61-62 delivered                 2   2  1    0.12 s
   day 10 re-sent with one fare fixed   1   1  1    0.11 s
   day 10 re-sent unchanged             0   0  0    0.05 s
   new cleaning rule (over 35 km)      62  10  1    1.32 s
2. features after all the runs 32243c2ee274bebc, rebuilt from scratch 32243c2ee274bebc
3. a job crashes after 31 of 62 days, and is retried from the start:
   append to one table       1,032,871 rows, 343,758 of them duplicates
   overwrite day partitions  689,113 rows, 0 of them duplicates
```

**Reading it.**

- **Only what changed is done again.** Over four runs, the first run took 1.13 to 1.24 s for 60 + 60 + 1 steps. With nothing new, hashing and skipping everything took 0.05 s. Two new days cost two partitions of each step and one features run (0.11 to 0.15 s). A corrected fare in day 10 reran exactly that day's two partitions and the features.
- **Contents, not clocks.** Sending day 10 again unchanged gave the file a new modification time, yet nothing reran, because its hash had not changed. Tools in the tradition of make compare modification times instead. Exercise L3.1 shows that they rerun this case for nothing and miss the new cleaning rule entirely, since code is an input they do not see unless it is declared as one.
- **Fingerprinting outputs stops reruns from spreading.** The rule that rides over 35 km are errors reran all 62 clean partitions, but only 10 of their outputs changed. The daily step saw identical inputs for the other 52 days and skipped them. Build tools that hash contents behave the same way.
- **Deterministic steps can be checked.** Deleting everything but the landing files and running again gave a features file with the same fingerprint, 32243c2ee274bebc, byte for byte. That check works only because no step writes a timestamp, a random number or rows in an arbitrary order into its output; the clean step keeps the input order on purpose.
- **Retries must not duplicate.** A job crashed after 31 of 62 days and was retried from the start. When each attempt appended files, 343,758 rows ended up twice. When each day went to its own partition, replaced as a whole, there were no duplicates. Appending is not idempotent; overwriting a partition is. The same idea lies behind "exactly once" in streaming systems: a message may arrive twice, so its effect must be safe to repeat.

In production, workflow schedulers such as Airflow, Dagster and Prefect run steps like these on a timetable, with retries, alerts and a record of every run, and dbt does the same for SQL transformations inside a warehouse. They differ in how they decide what to rerun. The questions of this layer are the ones to ask of any of them: what makes a step run again, what a retry does, and whether an output can be rebuilt from its inputs.

## [L3] Bigger than memory

Ten copies of the million rides, each moved 90 days later than the one before, make ten million rides from January 2026 to June 2028. As a CSV file that is 635 MB, and held in memory by Polars it takes most of a gigabyte. A real table may be a thousand times larger, so the question becomes how little of it a query has to read. Three ideas do most of the work.

- **Projection pushdown.** Columnar files such as Parquet store each column separately and compressed, so a query reads only the columns it uses.
- **Predicate pushdown.** Parquet stores the minimum and maximum of every column for each block of rows, called a row group, so a filter can skip blocks that cannot match.
- **Partition pruning.** A table split into directories by the values of a column, a hive-style partitioned layout such as `year=2027/month=3/city=Porto/`, lets a filter on that column skip whole files.

A lazy query engine sees the whole query before it reads anything, so it can apply all three. A streaming engine also works through the data in batches, so memory holds a batch rather than the whole table. The program asks one question seven ways, each in a fresh Python process that reports its time and its peak resident memory: how many rides were there in 2027, and what was their average fare, per city? Then it counts the row groups a reader must open, and combines partial results from 150 files, the way a cluster combines results from its machines.

```python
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
```

Output (`python3 ch3_8_bigger.py`, the fourth of four runs):

```text
1. 10,000,000 rides; files on disk:
   rides.csv                                635 MB
   rides.parquet                            131 MB
   parts/year=.../month=.../city=...        133 MB in 150 files
2. rides in 2027 and their average fare, per city; peak memory includes
   70 MB for Python with Polars and DuckDB loaded
   way                              seconds  peak MB   rides 2027  Madrid fare
   CSV, read all, then query           4.12      982    4,055,107  7.080961
   CSV, lazy scan                      4.13      362    4,055,107  7.080961
   Parquet, read all, then query       0.49      921    4,055,107  7.080961
   Parquet, lazy scan                  0.10      111    4,055,107  7.080961
   Parquet, lazy, streaming engine     0.09      113    4,055,107  7.080961
   Parquet, DuckDB SQL                 0.14      155    4,055,107  7.080961
   partitioned Parquet, lazy scan      0.05      107    4,055,107  7.080961
3. row groups whose minimum and maximum start allow rides from 2027:
   rides.parquet      42 of 100
   shuffled.parquet  100 of 100
4. the fare of all rides, from partial results of the 150 files:
            exact    combined correctly          combined naively
   mean    6.4467    6.4467 (sums / counts)        6.2238 (mean of means)
   median  5.9600    6.0000 (10-cent histogram)    5.6500 (median of medians)
```

![Scanning Parquet lazily peaks at 111 MB; reading the whole CSV first peaks at 982 MB. python/ch3_8_bigger.out, the fourth of four runs · 7 ways of asking one question of 10 million rides](images/08-1-scanning-parquet-lazily-peaks-at-111.png)

*python/ch3\_8\_bigger.out, the fourth of four runs · 7 ways of asking one question of 10 million rides*

**Reading it.**

- **Read less.** Over four runs, the lazy Parquet scan answered in 0.08 to 0.10 s at a peak of 107 to 111 MB, and about 70 MB of that is Python with the libraries loaded. Reading the same file whole first took 0.47 to 0.58 s and 920 to 977 MB. All seven ways give the same answer: 4,055,107 rides in 2027, and an average Madrid fare of 7.080961 euros.
- **Text is slow to read.** Even lazily, the CSV took 4.00 to 4.49 s, because every byte has to be parsed to find the columns. Laziness cut its peak from 914 to 950 MB down to 353 to 356 MB, but not its time. Convert a text file to Parquet once, and query that.
- **Streaming is for what does not fit.** Here the streaming engine changed nothing, because the lazy scan already kept memory low and the result is five rows. It matters when even the needed columns do not fit in memory, since it works through them in batches.
- **Sorting makes the statistics useful.** Sorted by start, each of the file's 100 row groups covers a narrow range of dates, and only 42 can hold rides from 2027, which are 41% of all rides. Shuffled, every row group spans all dates and none can be skipped. Tables are sorted, or clustered, by the columns that queries filter on for this reason.
- **Partitions skip whole files, at a price.** The partitioned layout answered in 0.05 to 0.07 s, opening only the 60 files of 2027 out of 150. Every file costs an open and a read of its footer, though, so a table cut into thousands of tiny files gets slower rather than faster; the next layer measures it. Partition by a column that most queries filter on, with few enough values that the files stay large.
- **Partial results must be combined with care.** Sums and counts combine exactly: the total of the 150 sums divided by the total of the counts gives a mean fare of 6.4467, the exact value. The mean of the 150 file means is 6.2238, because it gives a small Porto or Seville file as much weight as a large Madrid one, and their fares are lower. Medians do not combine at all: the median of the 150 medians is 5.65, against an exact 5.96. Merging histograms with 10-cent bins gives 6.00, within half a bin. Production engines use the same idea with better summaries, called sketches, that are small on every machine and merge exactly: t-digest or KLL for quantiles, HyperLogLog for counting distinct values.

This is how distributed engines such as Spark work. Each machine computes partial results on its share of the data. A shuffle then sends all the partial results for one key to one machine, which combines them. One machine with a columnar engine handles more than most people expect, ten million rows in a tenth of a second here. A cluster is worth its cost and its complexity only when the data or the work truly exceeds one machine.

## [L4] Warehouses and lakehouses

An organization's analytical data needs a home that many people and programs can query, that keeps working while tables change, and that can say what a table held last month. A data warehouse is a database built for this: tables in a schema the business understands, queried with SQL, changed through transactions. Its classic design is the star schema of Ralph Kimball. A fact table records events, here rides, with keys into small dimension tables that describe them, here cities and dates.

A data lake is cheaper and more open: files such as Parquet in object storage, readable by any engine, but without a database's guarantees. Two jobs writing at once, a crash halfway through a rewrite, or a reader arriving during a write can each leave a table in a state nobody intended. A lakehouse adds a table format on top of the files: a log of commits that says which files make up the table at each version. Michael Armbrust and colleagues at Databricks argued for this design under that name in 2021, and Delta Lake, Apache Iceberg and Apache Hudi are formats of this kind.

The module below is a table format in miniature. Data files are written once and never changed. Every change, whether an append, a delete or a compaction, is a new entry in a log, and a reader replays the log to find the files of the version it wants. A commit is a single atomic step that fails if another writer has already taken that version number, so a writer that loses the race finds out and can try again. The program after it compares a star schema with one wide table, then puts the table format through its paces.

```python
"""Chapter 3.8: Parquet files plus a log of commits, a lakehouse table format in miniature."""

import json
import os
import uuid
from pathlib import Path
from typing import Any

import polars as pl


class Conflict(Exception):
    """Another writer committed this version first."""


class Table:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.log = root / "_log"
        self.log.mkdir(parents=True, exist_ok=True)

    def version(self) -> int:
        """The latest committed version, or -1 for an empty table."""
        return max((int(p.stem) for p in self.log.glob("*.json")), default=-1)

    def entry(self, version: int) -> dict[str, Any]:
        return json.loads((self.log / f"{version:05d}.json").read_text())

    def files(self, version: int | None = None) -> list[str]:
        """Replay the log up to a version: the data files that made up the table then."""
        last = self.version() if version is None else version
        live: list[str] = []
        for v in range(last + 1):
            entry = self.entry(v)
            live = [f for f in live if f not in entry["remove"]] + entry["add"]
        return live

    def read(self, version: int | None = None) -> pl.DataFrame:
        return pl.read_parquet([self.root / f for f in self.files(version)])

    def write_file(self, df: pl.DataFrame) -> str:
        # A new name every time: a data file, once written, never changes
        name = f"{uuid.uuid4().hex}.parquet"
        df.write_parquet(self.root / name)
        return name

    def commit(self, base: int, add: list[str], remove: list[str], op: str) -> int:
        """Publish version base + 1 in one step, or fail if another writer got there first."""
        version = base + 1
        tmp = self.log / f"{uuid.uuid4().hex}.tmp"
        tmp.write_text(json.dumps({"op": op, "add": add, "remove": remove}))
        try:
            os.link(tmp, self.log / f"{version:05d}.json")  # fails if the name exists
        except FileExistsError:
            raise Conflict(f"version {version} already exists") from None
        finally:
            tmp.unlink()
        return version

    def append(self, df: pl.DataFrame) -> int:
        base = self.version()
        return self.commit(base, [self.write_file(df)], [], "append")

    def delete(self, where: pl.Expr) -> int:
        """Copy on write: rewrite only the files that hold rows to delete."""
        base = self.version()
        add, remove = [], []
        for name in self.files(base):
            df = pl.read_parquet(self.root / name)
            if df.filter(where).height > 0:
                remove.append(name)
                add.append(self.write_file(df.filter(~where.fill_null(False))))
        return self.commit(base, add, remove, "delete")

    def compact(self) -> int:
        """Rewrite all live files as one; the rows do not change."""
        base = self.version()
        return self.commit(
            base, [self.write_file(self.read(base))], self.files(base), "compact"
        )

    def vacuum(self, keep_from: int) -> int:
        """Delete data files that no version from keep_from onwards needs."""
        needed: set[str] = set()
        for v in range(keep_from, self.version() + 1):
            needed.update(self.files(v))
        gone = [p for p in self.root.glob("*.parquet") if p.name not in needed]
        for p in gone:
            p.unlink()
        return len(gone)
```

```python
"""Chapter 3.8, layer 3: a star schema, and a table with versions, time travel and safe commits."""

import shutil
import time
from datetime import date
from pathlib import Path

import duckdb
import polars as pl

from ch3_8_table import Conflict, Table

LAKE = Path("data/lake")
shutil.rmtree(LAKE, ignore_errors=True)
LAKE.mkdir(parents=True)
con = duckdb.connect()
rides = pl.read_parquet("data/rides.parquet")
cities = pl.read_csv("data/cities.csv")


def best_of(runs: int, query: str) -> float:
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        con.execute(query).fetchall()
        times.append(time.perf_counter() - t0)
    return min(times)


# 1. A star schema: one fact table of events, small dimension tables describing them
day = pl.col("start").dt.date()
dim_city = cities.with_row_index("city_key")
dim_date = (
    pl.DataFrame(
        {"date": pl.date_range(date(2026, 1, 1), date(2026, 3, 31), eager=True)}
    )
    .with_columns(date_key=pl.col("date").dt.strftime("%Y%m%d").cast(pl.Int32))
    .with_columns(
        weekday=pl.col("date").dt.strftime("%A"), month=pl.col("date").dt.month()
    )
)
fact = rides.join(dim_city.select("city", "city_key"), on="city").select(
    "ride_id",
    date_key=day.dt.strftime("%Y%m%d").cast(pl.Int32),
    city_key="city_key",
    start="start",
    distance_km="distance_km",
    duration_min="duration_min",
    fare_eur="fare_eur",
    payment="payment",
    rating="rating",
)
wide = rides.join(cities, on="city").join(
    dim_date, left_on=day, right_on="date", how="left"
)
for name, df in [("fact", fact), ("dim_city", dim_city), ("dim_date", dim_date)]:
    df.write_parquet(LAKE / f"{name}.parquet")
wide.write_parquet(LAKE / "wide.parquet")
star_mb = sum(
    (LAKE / f"{n}.parquet").stat().st_size for n in ["fact", "dim_city", "dim_date"]
)
wide_mb = (LAKE / "wide.parquet").stat().st_size
STAR = f"""
SELECT c.country, d.weekday, round(sum(f.fare_eur)) AS revenue
FROM '{LAKE}/fact.parquet' f
JOIN '{LAKE}/dim_city.parquet' c USING (city_key)
JOIN '{LAKE}/dim_date.parquet' d USING (date_key)
GROUP BY ALL ORDER BY ALL"""
WIDE = f"""
SELECT country, weekday, round(sum(fare_eur)) AS revenue
FROM '{LAKE}/wide.parquet' GROUP BY ALL ORDER BY ALL"""
rows = con.execute(STAR).fetchall()
same = rows == con.execute(WIDE).fetchall()
revenue = {(country, weekday): eur for country, weekday, eur in rows}
print("1. revenue by country and weekday, star schema and one wide table:")
print(f"   star schema  {star_mb / 1e6:5.1f} MB  {1000 * best_of(5, STAR):5.1f} ms")
print(f"   wide table   {wide_mb / 1e6:5.1f} MB  {1000 * best_of(5, WIDE):5.1f} ms")
print(f"   same answer: {same}; Spain on Mondays {revenue['Spain', 'Monday']:,.0f} EUR")

# 2. A table that remembers: every change is a new version in the log
table = Table(LAKE / "rides")
month = pl.col("start").dt.month()
for m in [1, 2, 3]:
    table.append(rides.filter(month == m))
table.delete((pl.col("city") == "Seville") & (day == date(2026, 3, 15)))
table.compact()
print("2. version  operation  files  rows")
for v in range(table.version() + 1):
    op, live = table.entry(v)["op"], table.files(v)
    print(f"   {v:7d}  {op:<9} {len(live):6d} {table.read(v).height:9,}")

# 3. Two jobs append the first week of April at the same time
april = rides.filter(day <= date(2026, 1, 7)).with_columns(
    pl.col("start") + pl.duration(days=90), ride_id=pl.col("ride_id") + 1_000_000
)
base = table.version()
card = table.write_file(april.filter(pl.col("payment") == "card"))
cash = table.write_file(april.filter(pl.col("payment") == "cash"))
table.commit(base, [card], [], "append")
print(f"3. job A (card) commits version {base + 1}")
try:
    table.commit(base, [cash], [], "append")
except Conflict as err:
    print(f"   job B (cash) fails: {err}")
    retry = table.commit(table.version(), [cash], [], "append")
    print(f"   job B retries on top of version {retry - 1} and commits version {retry}")
now, then = table.read().height, table.read(base).height
print(f"   rows now {now:,}; rows at version {base}: {then:,}")

# 4. A job writes its file and crashes before committing; then old files are cleaned up
table.write_file(rides.head(1000))
on_disk = len(list(table.root.glob("*.parquet")))
print(f"4. after a crash: version {table.version()}, {table.read().height:,} rows")
print(f"   files on disk {on_disk}, used by the latest version {len(table.files())}")
removed = table.vacuum(keep_from=table.version())
print(f"   vacuum keeping only the latest version removes {removed} files")
try:
    table.read(0)
except FileNotFoundError:
    print("   reading version 0 now fails: its files are gone")

# 5. Ninety small daily appends against one compacted file
daily = Table(LAKE / "daily")
for d in pl.date_range(date(2026, 1, 1), date(2026, 3, 31), eager=True):
    daily.append(rides.filter(day == d))
print("5. reading the whole table and summing fares by city:")
for label in ["90 daily files", "after compaction"]:
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        daily.read().group_by("city").agg(pl.col("fare_eur").sum())
        times.append(time.perf_counter() - t0)
    print(f"   {label:<17} {len(daily.files()):3d} files  {1000 * min(times):5.1f} ms")
    daily.compact()
```

Output (`python3 ch3_8_lakehouse.py`, the fourth of four runs; each time is the best of five queries):

```text
1. revenue by country and weekday, star schema and one wide table:
   star schema   14.4 MB   15.2 ms
   wide table    17.5 MB   10.7 ms
   same answer: True; Spain on Mondays 526,842 EUR
2. version  operation  files  rows
         0  append         1   343,758
         1  append         2   655,613
         2  append         3 1,000,000
         3  delete         3   998,880
         4  compact        1   998,880
3. job A (card) commits version 5
   job B (cash) fails: version 5 already exists
   job B retries on top of version 5 and commits version 6
   rows now 1,076,079; rows at version 4: 998,880
4. after a crash: version 6, 1,076,079 rows
   files on disk 8, used by the latest version 3
   vacuum keeping only the latest version removes 5 files
   reading version 0 now fails: its files are gone
5. reading the whole table and summing fares by city:
   90 daily files     90 files   55.7 ms
   after compaction    1 files   44.1 ms
```

**Reading it.**

- **Star or wide.** Both designs give the same answer; Spain's revenue on Mondays, for example, is 526,842 euros. The star schema stores each city's country and each date's weekday once, in small dimension tables, and takes 14.4 MB. The wide table repeats them on every ride and takes 17.5 MB, little more, because columnar compression makes repetition cheap. The wide table answers faster, in 10.6 to 11.6 ms over four runs against 15.2 to 17.3 ms, because it needs no join. Warehouses keep star schemas so that each dimension has one shared definition: a city's country changes in one row, not in a million. Many teams then publish wide tables built from them for analysis and machine learning.
- **Every change is a version.** The log holds three appends; a delete that removed the 1,120 rides of Seville on 15 March by rewriting only the March file, leaving 998,880 rows; and a compaction of the three files into one. Old files are never touched, so every version can still be read. This is time travel, and it is what a backtest needs to see data as it was then (chapter [3.6](06-splitting-and-validation.md), and the last layer of this chapter).
- **Optimistic concurrency.** Both jobs started from version 4 and wrote their files without locking anything. The card job committed version 5 first, the cash job's commit of version 5 failed, and it committed again on top of version 5 as version 6. Two appends never contradict each other, so this retry is safe. Exercise L4.4 shows a delete retried blindly after a compaction, which duplicates 343,267 rows. Here the atomic "create only if absent" step is a hard link on a local disk; on cloud object storage it needs a conditional write or a catalog service that hands out the versions.
- **A crash leaves an orphan, not damage.** The crashed job's file is on disk but in no version, so no reader ever sees it: 8 files on disk, 3 in use. Vacuum deleted the 5 files that no kept version needs, and with them the possibility of reading version 0. Retention is a choice between storage cost and how far back time travel reaches. Deleting personal data for good, as chapter [3.9](09-data-responsibility.md) discusses, also means deleting the old files that still hold it.
- **Many small files are slow.** Ninety daily appends left 90 files. Reading them took 55.4 to 64.3 ms, against 42.1 to 46.4 ms after compacting them into one. On object storage, where every file costs at least one network request, the gap is far larger, which is why table formats compact small files regularly.

## [L4] Batch and streaming

A batch job processes a bounded set of data, such as yesterday's rides, and finishes. A stream processor handles an unbounded sequence of events as they arrive and keeps its results up to date. The difference that matters is time. Every event has an event time, when it happened, and an arrival time, when the system received it. The two differ because of network delays, retries and phones that were offline. A count of rides per 15-minute window by event time is right only once all of that window's events have arrived, and in an unbounded stream nobody can be sure that they have.

The usual compromise, set out in the Dataflow model of Tyler Akidau and colleagues at Google in 2015, is a watermark: an estimate of the event time up to which the input is complete. Here it is the latest event time seen, minus an allowed delay. When the watermark passes the end of a window, the window's result is emitted. An event that arrives for a window already emitted is late, and this processor drops it. The program replays the million rides as end-of-ride events, 3% of them from phones that were offline for between a minute and three hours. It compares the stream's results with the batch answer computed from all the events.

```python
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
```

Output (`python3 ch3_8_streaming.py`, the fourth of four runs):

```text
1. 1,000,000 ride events; delay from event to arrival:
   median 7 s, 99th percentile 7209 s,
   over a minute for 3.2% of events
2. 15-minute windows per city (rides, fares), against the batch answer:
   allowed delay   late, dropped   windows exactly right   median wait
   0 s                    3.20%                51.2%           12 s
   10 s                   2.99%                53.3%           22 s
   1 min                  2.85%                54.8%           72 s
   5 min                  2.79%                55.4%          312 s
   30 min                 2.37%                60.4%         1812 s
   180 min                0.00%               100.0%        10812 s
   by arrival time: windows with the right number of rides 37.2%
3. Python: 0.21 s per pass, 4.7 million events per second
```

![Waiting for late events makes more windows right: 51% at once, 100% after three hours. python/ch3_8_streaming.out (the same table in rust/ch3_8/main.out) · 43,209 windows, 1 million events](images/08-2-waiting-for-late-events-makes-more.png)

*python/ch3\_8\_streaming.out (the same table in rust/ch3\_8/main.out) · 43,209 windows, 1 million events*

**Reading it.**

- **Every allowed delay trades completeness for speed.** Closing windows as soon as a later event arrives gives results a median of 12 s after a window ends. But then 3.20% of events arrive after their window has closed and are dropped, and only 51.2% of windows match the batch answer exactly. Waiting 30 minutes gets 60.4% right. Only waiting three hours, longer than any delay in this stream, gets every window right, with results three hours late.
- **The tail decides.** Most events arrive within seconds (the median delay is 7 s), so waiting 10 seconds or a minute changes little. What breaks windows is the 3.2% of events from offline phones, delayed by up to three hours. With about 23 rides per window and city, roughly half the windows contain at least one of them. Before choosing an allowed delay, measure the distribution of delays, and above all its tail.
- **Arrival time is not event time.** Counting each ride in the window in which it arrives needs no waiting at all, but only 37.2% of windows get the right count, fewer than with any watermark. Every event that crosses a window boundary on its way is counted in the wrong window. Use event time whenever the question is about when things happened.
- **Dropping late events is a choice.** A stream processor can instead keep a window's state for a while after emitting it and send a corrected result when a late event arrives. Exercise L4.3 measures the cost: with an allowed delay of 1 minute, 28,537 corrections, touching 45.2% of the windows, until all of them are right. Many systems combine the two approaches: a fast stream for results now, and a batch job that recomputes the same windows exactly once all the data is in.

A stream processor runs for months and may see millions of events per second, so its inner loop matters. The Rust version keeps the same state: open windows in a hash map, and their start times in a min-heap, a BinaryHeap of Reverse values. It reads the same events.csv and prints the same table.

```rust
//! Event-time windows closed by a watermark, the stream processor of ch3_8_streaming.py.

use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};

/// One ride event: when it arrived, when it happened, its city (0 to 4), its fare in cents.
#[derive(Clone, Copy)]
pub struct Event {
    pub arrival: i64,
    pub time: i64,
    pub city: usize,
    pub cents: i64,
}

/// For each (window start, city): rides, fares in cents, and the arrival time of the result.
pub type Results = HashMap<(i64, usize), (u32, i64, i64)>;

fn emit(results: &mut Results, start: i64, acc: [(u32, i64); 5], at: i64) {
    for (city, &(n, cents)) in acc.iter().enumerate() {
        if n > 0 {
            results.insert((start, city), (n, cents, at));
        }
    }
}

/// Count rides and sum fares per window and city; returns the results and the late events.
pub fn run(stream: &[Event], window: i64, allowed: i64) -> (Results, usize) {
    let mut open: HashMap<i64, [(u32, i64); 5]> = HashMap::new();
    let mut starts = BinaryHeap::new(); // open window starts, smallest first
    let mut results = Results::new();
    let (mut watermark, mut late) = (i64::MIN, 0);
    for e in stream {
        let start = e.time - e.time.rem_euclid(window);
        if start + window <= watermark {
            late += 1; // its window has been closed already
            continue;
        }
        let acc = open.entry(start).or_insert_with(|| {
            starts.push(Reverse(start));
            [(0, 0); 5]
        });
        acc[e.city].0 += 1;
        acc[e.city].1 += e.cents;
        watermark = watermark.max(e.time - allowed);
        while let Some(&Reverse(s)) = starts.peek() {
            if s + window > watermark {
                break;
            }
            starts.pop();
            emit(&mut results, s, open.remove(&s).unwrap(), e.arrival);
        }
    }
    let last = stream.last().map_or(0, |e| e.arrival);
    for (s, acc) in open {
        emit(&mut results, s, acc, last); // the stream ends: flush what is left
    }
    (results, late)
}

/// Share of windows exactly equal to the batch answer, and the median wait after a window ends.
pub fn score(
    results: &Results,
    truth: &HashMap<(i64, usize), (u32, i64)>,
    window: i64,
) -> (f64, f64) {
    let right = truth
        .iter()
        .filter(|(k, v)| results.get(k).is_some_and(|r| (r.0, r.1) == **v))
        .count();
    let mut waits: Vec<i64> = results
        .iter()
        .map(|(&(s, _), r)| r.2 - (s + window))
        .collect();
    waits.sort_unstable();
    let n = waits.len();
    let median = if n % 2 == 1 {
        waits[n / 2] as f64
    } else {
        (waits[n / 2 - 1] + waits[n / 2]) as f64 / 2.0
    };
    (right as f64 / truth.len() as f64, median)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ev(arrival: i64, time: i64) -> Event {
        Event {
            arrival,
            time,
            city: 0,
            cents: 100,
        }
    }

    #[test]
    fn in_order_stream_needs_no_delay() {
        let stream: Vec<Event> = (0..100).map(|t| ev(t * 60, t * 60)).collect();
        let (results, late) = run(&stream, 900, 0);
        assert_eq!(late, 0);
        assert_eq!(results.len(), 7); // 100 minutes: six full windows and a partial one
        assert_eq!(results[&(0, 0)].0, 15);
    }

    #[test]
    fn late_event_dropped_unless_delay_allows_it() {
        let stream = vec![ev(10, 10), ev(2000, 2000), ev(2001, 20)];
        assert_eq!(run(&stream, 900, 0).1, 1);
        let (results, late) = run(&stream, 900, 3600);
        assert_eq!(late, 0);
        assert_eq!(results[&(0, 0)].0, 2);
    }
}
```

```rust
//! Read the ride events written by ch3_8_streaming.py, run the stream processor, and time it.

use std::collections::HashMap;
use std::fs;
use std::time::Instant;

use ch3_8::{Event, run, score};

const WINDOW: i64 = 15 * 60;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let text = fs::read_to_string("../../python/data/events.csv")?;
    let mut stream = Vec::new();
    for line in text.lines().skip(1) {
        let v: Vec<i64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        stream.push(Event {
            arrival: v[0],
            time: v[1],
            city: v[2] as usize,
            cents: v[3],
        });
    }
    let mut truth: HashMap<(i64, usize), (u32, i64)> = HashMap::new();
    for e in &stream {
        let t = truth
            .entry((e.time - e.time.rem_euclid(WINDOW), e.city))
            .or_default();
        t.0 += 1;
        t.1 += e.cents;
    }
    println!(
        "{} events, {} windows in the batch answer",
        stream.len(),
        truth.len()
    );
    println!("   allowed delay   late, dropped   windows exactly right   median wait");
    let mut ms = Vec::new();
    for allowed in [0, 10, 60, 300, 1800, 3 * 3600] {
        let start = Instant::now();
        let (results, late) = run(&stream, WINDOW, allowed);
        ms.push(start.elapsed().as_secs_f64() * 1e3);
        let (right, wait) = score(&results, &truth, WINDOW);
        let label = if allowed >= 60 {
            format!("{} min", allowed / 60)
        } else {
            format!("{allowed} s")
        };
        let late_pct = late as f64 / stream.len() as f64 * 100.0;
        println!(
            "   {label:<15} {late_pct:>11.2}% {:>19.1}% {wait:>12.0} s",
            right * 100.0
        );
    }
    let mean = ms.iter().sum::<f64>() / ms.len() as f64;
    let millions = stream.len() as f64 / mean / 1e3;
    println!("Rust: {mean:.1} ms per pass, {millions:.1} million events per second");
    Ok(())
}
```

Output (`cargo run --release` in rust/ch3\_8, the fourth of four runs), then `cargo test --release`:

```text
1000000 events, 43209 windows in the batch answer
   allowed delay   late, dropped   windows exactly right   median wait
   0 s                    3.20%                51.2%           12 s
   10 s                   2.99%                53.3%           22 s
   1 min                  2.85%                54.8%           72 s
   5 min                  2.79%                55.4%          312 s
   30 min                 2.37%                60.4%         1812 s
   180 min                0.00%               100.0%        10812 s
Rust: 20.2 ms per pass, 49.5 million events per second

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Reading it.**

- **The same answers.** The table matches Python's character for character (exercise L4.6). The tests check an in-order stream, which needs no allowed delay, and a late event, which is dropped unless the delay allows it.
- **Speed.** Over four runs a pass took 20.2 to 27.9 ms in Rust, 36 to 50 million events per second, against 0.20 to 0.21 s and 4.7 to 4.9 million in Python: 7.5 to 10 times faster. Production stream processors such as Apache Flink and Kafka Streams add what this sketch leaves out: state saved in checkpoints so that a crash loses nothing, keys spread over many machines, and outputs that stay correct when an event is delivered twice.

## [L4] Data quality checks

A model trained or scored on bad data fails quietly: no error is raised, and the numbers are simply wrong. Data quality checks are tests that run on every delivery before it is used, the way unit tests run on every change of code. Sebastian Schelter and colleagues at Amazon described their system Deequ in 2018 as unit tests for data. Eric Breck and colleagues at Google described in 2019 how TFX validates both training and serving data. Checks come in a few kinds:

- **Schema checks** compare column names and types with an agreed contract.
- **Volume and freshness checks** ask whether the expected amount of data arrived, and for the right period.
- **Uniqueness, completeness and range checks** look at individual values: duplicate keys, missing values, impossible values.
- **Distribution checks** compare the batch with recent history, because many errors produce values that are each plausible but wrong together.

The program sends 90 daily batches of rides through eight checks, each judged against the last 14 accepted batches. On ten of the days something goes wrong in the way it does in real systems. A batch on which any check fires is held back for a person to look at and does not join the history.

```python
"""Chapter 3.8, layer 5: checks on each day's batch of rides, and the incidents they catch."""

from datetime import date, timedelta

import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
CONTRACT = dict(rides.schema)  # the agreed columns and types
CHECKS = ["schema", "volume", "unique", "nulls", "ranges", "dates", "cities", "drift"]
rng = np.random.default_rng(5)


def batch_for(day: date) -> pl.DataFrame:
    return rides.filter(pl.col("start").dt.date() == day).sort("start")


def incident(n: int, day: date, df: pl.DataFrame) -> tuple[str, pl.DataFrame]:
    """What goes wrong on some days; returns a description and the damaged batch."""
    match n:
        case 21:
            card = pl.col("payment") == "card"
            return "card and cash swapped", df.with_columns(
                payment=pl.when(card).then(pl.lit("cash")).otherwise(pl.lit("card"))
            )
        case 35:
            return "loaded twice", pl.concat([df, df])
        case 42:
            return "distance sent in miles", df.with_columns(
                (pl.col("distance_km") / 1.609344).round(2)
            )
        case 49:
            return "Seville feed down", df.filter(pl.col("city") != "Seville")
        case 56:
            lost = pl.Series(rng.random(len(df)) < 0.3)
            return "30% of fares lost", df.with_columns(
                fare_eur=pl.when(lost).then(None).otherwise("fare_eur")
            )
        case 63:
            return "column renamed", df.rename({"fare_eur": "fare"})
        case 70:
            return "yesterday re-sent", batch_for(day - timedelta(days=1))
        case 77:
            madrid = pl.col("city") == "Madrid"
            return "Madrid prices up 10%", df.with_columns(
                fare_eur=pl.when(madrid)
                .then(pl.col("fare_eur") * 1.1)
                .otherwise("fare_eur")
            )
        case 84:
            return "clock one hour ahead", df.with_columns(
                pl.col("start") + pl.duration(hours=1)
            )
        case 88:
            swap = pl.Series(rng.random(len(df)) < 0.02)
            return "fare and distance swapped in 2%", df.with_columns(
                distance_km=pl.when(swap).then("fare_eur").otherwise("distance_km"),
                fare_eur=pl.when(swap).then("distance_km").otherwise("fare_eur"),
            )
    return "", df


def run_checks(
    df: pl.DataFrame, day: date, past: list[pl.DataFrame], seen: pl.Series
) -> set[str]:
    """The names of the checks that fire, judged against the last 14 accepted batches."""
    if dict(df.schema) != CONTRACT:
        return {"schema"}  # nothing else can be trusted
    fired = set()
    if abs(len(df) / np.median([len(p) for p in past]) - 1) > 0.05:
        fired.add("volume")
    if df["ride_id"].n_unique() < len(df) or df["ride_id"].is_in(seen.implode()).any():
        fired.add("unique")
    for col in df.columns:
        usual = max(p[col].null_count() / len(p) for p in past)
        if df[col].null_count() / len(df) > usual + 0.02:
            fired.add("nulls")
    bad = (
        ~pl.col("distance_km").is_between(0.01, 200)
        | ~pl.col("duration_min").is_between(0.1, 600)
        | ~pl.col("fare_eur").is_between(2.5, 500)
        | ~pl.col("rating").is_between(1, 5)
    )
    if df.select(bad.fill_null(False).any()).item():
        fired.add("ranges")
    if (df["start"].dt.date() != day).any():
        fired.add("dates")
    share = df["city"].value_counts(normalize=True)
    usual_share = pl.concat(past)["city"].value_counts(normalize=True)
    both = usual_share.join(share, on="city", how="left", suffix="_now").fill_null(0)
    gap = (both["proportion"] - both["proportion_now"]).abs().to_numpy()
    if gap.max() > 0.05:
        fired.add("cities")
    for col in ["distance_km", "fare_eur"]:
        means = np.array([p[col].to_numpy().mean() for p in past])
        if abs(df[col].to_numpy().mean() - means.mean()) > 4 * means.std():
            fired.add("drift")
    return fired


accepted: list[pl.DataFrame] = []
seen = pl.Series("ride_id", [], dtype=pl.Int64)
false_alarms = {c: 0 for c in CHECKS}
normal_days = 0
print("1. checks that fire on the days with an incident:")
for n in range(1, 91):
    day = date(2026, 1, 1) + timedelta(days=n - 1)
    what, batch = incident(n, day, batch_for(day))
    if len(accepted) >= 14:
        fired = run_checks(batch, day, accepted[-14:], seen)
        if what:
            names = ", ".join(c for c in CHECKS if c in fired) or "none"
            print(f"   day {n:2d}  {what:<32} {names}")
        else:
            normal_days += 1
            for c in fired:
                false_alarms[c] += 1
        if fired:
            continue  # the batch is held back for a person to look at
    accepted.append(batch)
    seen = pl.concat([seen, batch["ride_id"]])
print(f"2. false alarms on {normal_days} normal days:")
print("   " + "  ".join(f"{c} {false_alarms[c]}" for c in CHECKS))
```

Output (`python3 ch3_8_quality.py`):

```text
1. checks that fire on the days with an incident:
   day 21  card and cash swapped            none
   day 35  loaded twice                     volume, unique
   day 42  distance sent in miles           drift
   day 49  Seville feed down                volume, cities, drift
   day 56  30% of fares lost                nulls
   day 63  column renamed                   schema
   day 70  yesterday re-sent                unique, dates
   day 77  Madrid prices up 10%             drift
   day 84  clock one hour ahead             dates
   day 88  fare and distance swapped in 2%  ranges, drift
2. false alarms on 66 normal days:
   schema 0  volume 0  unique 0  nulls 0  ranges 0  dates 0  cities 0  drift 1
```

**Reading it.**

- **Each kind of check catches its own kind of incident.** A double load showed up in the volume and in duplicate ride ids. Yesterday's file sent again showed up in ids seen before and in the dates. A renamed column failed the schema, lost fares raised the share of nulls, and a clock one hour ahead put rides on the wrong date. No single check would have caught all of them.
- **Plausible values need distribution checks.** Distances in miles are all valid distances, so the range check passed them. Only the drift check, which compares the day's mean with the means of the last 14 days, saw the average distance fall by 38%. The Seville outage moved the city mix and the mean fare as well as the volume.
- **An alert is a question, not a verdict.** Madrid's prices really did rise by 10% on day 77, and the drift check was right to fire. The right response is to accept the batch and update the expectations, not to discard real data. Deciding who answers an alert, and how fast, is part of designing the checks.
- **What nobody checks, nobody catches.** Card and cash swapped passed every check, because no check looked at the payment mix, and the batch joined the history. The rows with fare and distance swapped were caught only because short distances became fares below the minimum of 2.50 euros, a lucky accident of this data. Good checks come from knowing how data breaks, and a distribution check on every column is a cheap baseline.
- **Thresholds trade misses for false alarms.** The drift check raised one false alarm in 66 normal days: day 47, 5.24 standard deviations from the mean of the last 14 days. Exercise L4.5 shows that a threshold of 6 standard deviations removes it, but the drift check then misses the swapped rows; at 8 it also misses the Seville outage, which other checks still catch. With only 14 days of history the spread itself is estimated poorly, so a longer history or a more robust estimate of the spread helps.

Libraries such as Great Expectations, Deequ, TensorFlow Data Validation and Pandera provide checks like these declaratively, and store their results over time. A data contract writes the expected schema and rules down as an agreement between the team that produces a dataset and the teams that use it, so that a change like the renamed column is negotiated before it ships rather than discovered after.

## [L5] Point in time, lineage and versions

Chapter [3.6](06-splitting-and-validation.md) showed that a feature computed with information from after the moment of prediction leaks the answer. In a data platform this happens without anyone writing an obviously wrong line. A feature table is overwritten every night with the latest values, a backtest joins those values to labels from months ago, and the model learns from a future it will never have in production. The cure is a point-in-time join: for each training example, take each feature as it was known at the example's cutoff, the moment the prediction would have been made. Feature stores such as Feast are built around this join. They keep every version of every feature together with the time it became valid.

The program simulates 20,000 riders over 26 weeks; each rides at a personal rate until they quietly stop. A weekly job writes a row into the table format of the previous layer for every rider who rode in the past week: rides so far, first and last ride day, and average fare. The task is to predict, at each weekly cutoff, which riders will not ride in the next 28 days. Three ways of joining features to cutoffs are compared:

- the latest values, as left by the last job;
- snapshots stamped with the start of the week they summarize, a common off-by-one-period mistake;
- a point-in-time join, which takes each rider's last row stamped at or before the cutoff (an as-of join).

Each model is trained on the cutoffs of weeks 6 to 14 and tested on weeks 18 to 21. It is tested first with features joined its own way, the backtest a team would report, then with point-in-time features, which is what production will actually give it. The gap between week 14 and week 18 matters too: the labels of the week 14 cutoff are complete only on day 126, the start of week 18. Training on later cutoffs would use labels that did not yet exist when the model was supposedly deployed. The second half of the program saves a manifest beside a training set, then corrects the feature table: 5% of the rides of week 10 arrived late, after week 11's job had already run.

```python
"""Chapter 3.8, layer 6: point-in-time features, and a training set that can be rebuilt."""

import hashlib
import inspect
import shutil
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import (  # type: ignore[import-untyped]
    HistGradientBoostingClassifier,
)
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_8_table import Table

# 20,000 riders over 26 weeks; each rides at a personal rate until they quietly stop
rng = np.random.default_rng(12)
RIDERS, DAYS = 20_000, 182
signup = rng.integers(0, 70, RIDERS)
stop = np.minimum(signup + rng.exponential(80, RIDERS), DAYS)
active = np.clip(stop - signup, 0, None)
per_rider = rng.poisson(rng.gamma(2.0, 1.0, RIDERS) / 7 * active)
rider = np.repeat(np.arange(RIDERS), per_rider)
day = (signup[rider] + rng.random(len(rider)) * active[rider]).astype(np.int64)
rides = pl.DataFrame(
    {"rider": rider, "day": day, "fare": rng.lognormal(1.6, 0.4, len(rider))}
)
# 5% of the rides of week 10 reach the system late
late = (pl.col("day") // 7 == 10) & pl.Series(rng.random(len(rider)) < 0.05)


def snapshot(known: pl.DataFrame, week: int, stamp: int) -> pl.DataFrame:
    """Features from rides before the start of `week`, for riders who rode in the week before."""
    past = known.filter(pl.col("day") < 7 * week)
    changed = past.filter(pl.col("day") >= 7 * (week - 1))["rider"].unique()
    return (
        past.filter(pl.col("rider").is_in(changed.implode()))
        .group_by("rider")
        .agg(
            rides=pl.len(),
            first=pl.col("day").min(),
            last=pl.col("day").max(),
            fare=pl.col("fare").mean(),
        )
        .with_columns(week=pl.lit(stamp))
        .sort("rider")
    )


# The feature table, one version per weekly job; week 11's job missed the late rides
root = Path("data/lake/rider_features")
shutil.rmtree(root, ignore_errors=True)
table = Table(root)
for w in range(1, 27):
    table.append(snapshot(rides.filter(~late) if w == 11 else rides, w, w))
# The same weekly job, but each row stamped with the start of the week it summarizes
start_of_week = pl.concat([snapshot(rides, w + 1, w) for w in range(26)])


def examples(features: pl.DataFrame, weeks: range) -> pl.DataFrame:
    """One row per rider and cutoff: features as joined, label = no ride in the next 28 days."""
    rows = []
    for k in weeks:
        c = 7 * k
        seen = (
            rides.filter(pl.col("day") < c)["rider"]
            .unique()
            .to_frame()
            .with_columns(week=pl.lit(k))
        )
        later = rides.filter(pl.col("day").is_between(c, c + 27))["rider"].unique()
        rows.append(
            seen.sort("week")
            # each rider's last feature row with week <= k
            .join_asof(
                features.sort("week"), on="week", by="rider", check_sortedness=False
            )
            .with_columns(
                churned=~pl.col("rider").is_in(later.implode()),
                since=c - pl.col("last"),
                tenure=c - pl.col("first"),
            )
            .with_columns(per_week=pl.col("rides") / (pl.col("tenure") / 7 + 1))
        )
    return pl.concat(rows)


COLS = ["since", "tenure", "rides", "per_week", "fare"]
latest = table.read().sort("week").group_by("rider").last().with_columns(week=pl.lit(0))
history = table.read()
# Labels of the last training cutoff (week 14) are known by day 7 * 14 + 28 = 126, week 18
train_weeks, test_weeks = range(6, 15), range(18, 22)
real = examples(history, test_weeks)
print("1. predicting which riders stop (no ride in 28 days); ROC AUC")
print("   features joined as                  backtest   in production")
for name, feats in [
    ("the latest values", latest),
    ("snapshots stamped a week early", start_of_week),
    ("of the cutoff (point in time)", history),
]:
    train, test = examples(feats, train_weeks), examples(feats, test_weeks)
    model = HistGradientBoostingClassifier(random_state=0).fit(
        train[COLS], train["churned"]
    )
    backtest = roc_auc_score(test["churned"], model.predict_proba(test[COLS])[:, 1])
    prod = roc_auc_score(real["churned"], model.predict_proba(real[COLS])[:, 1])
    print(f"   {name:<35} {backtest:8.3f} {prod:15.3f}")


# 2. A training set with a manifest, then a late correction to the feature table
def build(version: int) -> pl.DataFrame:
    return examples(table.read(version), train_weeks).sort("week", "rider")


def fingerprint(df: pl.DataFrame) -> str:
    return hashlib.sha256(df.write_csv().encode()).hexdigest()[:16]


version = table.version()
train = build(version)
manifest = {
    "features": f"rider_features, version {version}",
    "label": "churned_28d v1: no ride in the 28 days from the cutoff",
    "cutoffs": f"weeks {train_weeks.start} to {train_weeks.stop - 1}",
    "code": hashlib.sha256(inspect.getsource(examples).encode()).hexdigest()[:16],
    "rows": train.height,
    "content": fingerprint(train),
}
print("2. manifest saved with the training set:")
for key, value in manifest.items():
    print(f"   {key:<9} {value}")
table.delete(pl.col("week") == 11)
table.append(snapshot(rides, 11, 11))  # week 11 recomputed with the late rides
print(f"3. after the correction (table version {table.version()}), the training set")
print(f"   rebuilt from the latest version  {fingerprint(build(table.version()))}")
print(f"   rebuilt from version {version}         {fingerprint(build(version))}")
```

Output (`python3 ch3_8_point_in_time.py`):

```text
1. predicting which riders stop (no ride in 28 days); ROC AUC
   features joined as                  backtest   in production
   the latest values                      1.000           0.951
   snapshots stamped a week early         0.992           0.958
   of the cutoff (point in time)          0.973           0.973
2. manifest saved with the training set:
   features  rider_features, version 25
   label     churned_28d v1: no ride in the 28 days from the cutoff
   cutoffs   weeks 6 to 14
   code      1895341f35c5d70f
   rows      141588
   content   c10c5c65cbef9d5e
3. after the correction (table version 27), the training set
   rebuilt from the latest version  4e50865ceb3947f8
   rebuilt from version 25         c10c5c65cbef9d5e
```

**Reading it.**

- **A leak looks like excellence.** With the latest values the backtest AUC is 1.000. A rider's last ride day, taken from the end of the data, says whether they rode after the cutoff, and that is the label. In production the same model scores 0.951, below the 0.973 of the model trained on point-in-time features. The backtest overstated the leaky model by 0.049 and would have chosen the worse of the two.
- **Off by one period is enough.** Rows stamped with the start of the week they summarize include up to six days that, at the cutoff, still lie in the future: 0.992 in the backtest, 0.958 in production. Leaks like this hide in naming conventions such as "week of" or "as of", so every timestamp in a feature table needs a definition: when the value became known, not only which period it describes.
- **Point in time makes the backtest honest.** With point-in-time features the backtest and production agree, at 0.973, because the backtest sees exactly what production sees. With real changes over time the two numbers would differ, but the difference would then be news about the world rather than an artefact of the join.
- **A manifest makes a training set reproducible.** It records the feature table's version, the label's definition and version, the cutoffs, a hash of the code that built the examples, the number of rows and a hash of the contents. After the correction, building from the latest version gives a different training set, 4e50865ceb3947f8; exercise L5.7 finds 1,634 of its 141,588 rows changed. Building from version 25, as the manifest says, reproduces the original fingerprint, c10c5c65cbef9d5e, byte for byte. That is what lets a model be audited, debugged or retrained months later on exactly what it learned from.

Labels need the same discipline (chapter [3.7](07-labeling-and-annotation.md)). Each label is stored with its source, whether an annotator, a rule or a model, with the guideline version and with the time it was made. The label table is versioned like any other table, and a training set names the label version it used, as the manifest above does with churned\_28d v1. When the guidelines change, items are labelled again into a new version rather than overwritten, so that older models stay explainable. Lineage tools, such as those built on the OpenLineage standard, record these links across a whole organization: which job read which version of which table to write which output.

## Summary

- Make pipelines safe to rerun. Decide what to rerun by hashing each step's code and the contents of its inputs, and split the work into partitions, so that new or corrected data reruns only its own partitions. Write outputs atomically, and make retries overwrite rather than append: an appending retry here duplicated 343,758 rows.
- Read only what a query needs: the columns, the row groups and the files. A lazy scan of ten million rides in Parquet peaked at about 100 MB, against 950 MB for reading the CSV whole. Sorting the file let a filter skip 58 of its 100 row groups. Partial results combine exactly for sums and counts only; the mean of the file means was off by 0.22 euros.
- A star schema keeps one definition of every dimension. A lakehouse table is immutable files plus a log of atomic commits, which gives versions, time travel and safe concurrent writers. Old files must eventually be vacuumed, which ends time travel to the versions that used them, and small files must be compacted.
- A stream counts by event time and closes windows with a watermark, trading completeness against delay. Only 51.2% of the windows were exactly right without waiting, and all of them only after three hours, because of the long tail of offline phones. Counting by arrival time got only 37.2% right.
- Check every batch before it is used: schema, volume, uniqueness, nulls, ranges, dates, category mix and drift against recent history. Each kind of check caught its own incidents, and only the drift check caught plausible but wrong values. A swap that no check covered went through, and thresholds trade false alarms against misses.
- Join features as they were known at each cutoff, leave a gap for the labels to mature, and save a manifest of versions and hashes with every training set. A backtest on the latest values reported an AUC of 1.000 for a model that scored 0.951 in production. Versioned tables rebuilt a training set byte for byte after a correction.

## Cheat sheet

| Task | Code |
| --- | --- |
| Decide a rerun from code and input contents | `digest(inspect.getsource(fn).encode(), *(p.read_bytes() for p in inputs))` |
| Write without half-written files | `df.write_parquet(tmp)` then `os.replace(tmp, path)` |
| Lazy query with pushdown | `pl.scan_parquet(path).filter(...).group_by(...).agg(...).collect()` |
| Streaming engine | `.collect(engine="streaming")` |
| Write a hive-partitioned dataset | `df.write_parquet(folder, partition_by=["year", "month"])` |
| Read it with partition pruning | `pl.scan_parquet(folder, hive_partitioning=True).filter(pl.col("year") == 2027)` |
| Row-group statistics | `pq.ParquetFile(path).metadata.row_group(i).column(j).statistics` |
| SQL over Parquet files | `duckdb.connect().execute("SELECT ... FROM 'rides.parquet'").fetchall()` |
| Create a file only if it does not exist | `os.link(tmp, final)`, which raises `FileExistsError` if `final` exists |
| Read an old version of a table | `Table(root).read(version)` in `ch3_8_table.py` |
| Start of an event's tumbling window | `t - t % WINDOW` |
| Advance a watermark | `watermark = max(watermark, t - allowed)` |
| Null share against recent history | `df[col].null_count() / len(df) > usual + 0.02` |
| Point-in-time join | `cutoffs.join_asof(features, on="week", by="rider")`, both sorted by `week` |
| Fingerprint a training set | `hashlib.sha256(df.write_csv().encode()).hexdigest()` |

## Exercises

**L3.1.** Replace the content hashes of the pipeline with modification times, as make does: rerun a step when any of its inputs is newer than its output. Count the steps rerun for the same six events.

**L3.2.** Compute the standard deviation of all fares from partial results of the 150 files, without holding all fares at once. Compare sums of squares, merging counts, means and squared deviations, and the mean of the 150 standard deviations.

**L4.3.** Instead of dropping a late event, send a corrected result for its window. How many corrections are sent with allowed delays of 0 s, 1 minute and 5 minutes, and what share of the windows needs one?

**L4.4.** A compaction and a delete start from the same version of the table, and the compaction commits first. Retry the delete by committing its prepared files again on top of the new version, then by redoing the delete. Count the rows, the duplicates and the rows that should have been deleted.

**L4.5.** Try drift thresholds of 3, 4, 5, 6 and 8 standard deviations. How many false alarms do the normal days raise, and which incident days does the drift check still catch?

**L4.6.** Compare the tables and the speed of the Rust and Python stream processors.

**L5.7.** Count the rows of the training set that changed with the correction to week 11, and compare the production AUC of models trained on versions 25 and 27 of the feature table.

**Answer sketches.** The numbers come from `ch3_8_exercise_check.py`, whose output is saved as `ch3_8_exercise_check.out`.

- **L3.1.** Modification times give 60 60 1, 0 0 0, 2 2 1 and 1 1 1 for the first four events, as hashes do. Sending day 10 again unchanged reruns 1 1 1 for nothing. The new cleaning rule reruns nothing at all, 0 0 0, and leaves partitions built by the old rule with nothing to show it. Hashing contents fixes the first problem; hashing the code, or at least declaring it as an input, fixes the second.
- **L3.2.** Exact: 2.231025467523. From sums and sums of squares: 2.231025467523. By merging counts, means and squared deviations, the method of Chan, Golub and LeVeque: 2.231025467523. The mean of the 150 standard deviations is 2.089608734724, too small because it ignores how far the file means are from each other. The sums-of-squares formula agrees here to twelve digits, but it subtracts two large numbers, and it loses precision when the mean is large compared with the spread; the merging formula does not.
- **L4.3.** With no allowed delay, 31,974 corrections touch 48.8% of the windows; with 1 minute, 28,537 touch 45.2%; with 5 minutes, 27,888 touch 44.6%. Every window ends up exactly right. The price is more output, consumers that must replace earlier results rather than append them, and state kept for every window as long as corrections are accepted, so in practice there is still a second limit after which late events are dropped.
- **L4.4.** The blind retry leaves 1,343,267 rows, of which 343,267 are duplicates: all of March except the deleted rides. The 1,120 rides that should have been deleted are still there, inside the compacted file. Redoing the delete leaves 998,880 rows, no duplicates and nothing left to delete. After a conflict an append can be committed again as it is, but a rewrite must be redone against the new version. Real table formats detect this case, for example by checking that the files a commit removes are still part of the table.
- **L4.5.** At 3, 4 and 5 standard deviations there is 1 false alarm, day 47, and the drift check catches days 42, 49, 77 and 88. At 6 there is no false alarm, and it catches days 42, 49 and 77. At 8 it catches only 42 and 77. The two largest scores on normal days are 5.24 and 2.99, so the false alarm is a single unusual day. A threshold just above it buys silence at the price of missing the swapped rows, which then only the range check catches.
- **L4.6.** The tables are identical. Over four runs each, Python takes 0.20 to 0.21 s per pass, 4.7 to 4.9 million events per second, and Rust 20.2 to 27.9 ms, 35.9 to 49.5 million: 7.5 to 10 times faster.
- **L5.7.** 1,634 of the 141,588 rows differ, all at the cutoffs of weeks 11 to 14, because a rider keeps the corrected week-11 row until their next ride. The models trained on versions 25 and 27 score 0.9726 and 0.9725 in production. A correction can be invisible in the metric and still matter: without versions, nobody could rebuild the training set behind the deployed model.

## Interview questions

**L3. What makes a data pipeline safe to rerun?** Deterministic steps, which give the same output for the same inputs. Idempotent writes, which overwrite a partition or update rows by key instead of appending. Atomic outputs, written and then renamed or committed in one step. And incremental reruns decided by what actually changed, best by hashing code and input contents. Then a crash or a retry costs time, never correctness, and a backfill is just a rerun.

**L3. A query over a large table is slow and runs out of memory. What do you check?** The file format: a columnar, compressed format such as Parquet rather than CSV. Whether the engine is lazy, so that it can push column selection and filters down to the reader. Whether the data is sorted or partitioned by the columns the query filters on, so that statistics and partitions can skip data. The number and size of the files. And whether the question needs all the data at all. Only after that, more memory or a cluster.

**L4. What is a lakehouse, and how does a table format give a data lake transactions?** Open files such as Parquet in cheap storage, plus a log that lists which immutable files make up each version of a table. Writers add new files, then commit a log entry with an atomic "create if absent" step. Readers see one consistent version, conflicts are detected optimistically, and old versions stay readable until they are vacuumed. Delta Lake, Iceberg and Hudi add checkpoints of the log, schema evolution and finer conflict checks.

**L4. Event time or processing time: what is a watermark, and what do you do with late data?** Event time is when something happened; processing time is when the system handles it. Windows should use event time when the results describe the world. A watermark is the system's estimate that no more events older than a given time will arrive, and it decides when windows close. Late data can be dropped, used to correct results that were already sent, or set aside for a batch recomputation. The allowed lateness trades delay, completeness and the amount of state kept.

**L4. Which data quality checks would you put on a daily feed of training data?** The schema against a contract; volume and freshness; unique keys, to catch duplicate loads; null shares and ranges per column; the mix of categories; drift against recent history, with thresholds estimated from that history; and checks on the labels themselves. Failing batches are held back, an owner is alerted, and results are recorded over time. Thresholds are tuned against false alarms, and an alert is treated as a question, since some alerts reflect real changes.

**L5. What is a point-in-time join, and why do feature stores need one?** For each training example, it takes every feature's value as it was known at the example's timestamp: an as-of join on the times the values became valid. Training then sees exactly what serving would have seen. Without it, overwritten feature tables leak the future; in this chapter a backtest reported an AUC of 1.000 for a model that scored 0.951 in production. Feature stores keep timestamped histories of features and serve the same definitions online, which avoids both the leak and differences between training and serving.

**L5. How do you make a model's training data reproducible a year later?** Version everything it depends on: raw and feature tables, through table-format versions or snapshots retained long enough; labels, with their guideline versions; the code, by commit; and the configuration, such as cutoffs and label definitions. Save a manifest with all of them and a content hash of the training set, and check the hash by rebuilding it automatically. Plan retention together with deletion duties (chapter [3.9](09-data-responsibility.md)), since keeping every version also keeps data that may have to be deleted.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L3 | Martin Kleppmann and Chris Riccomini, *Designing Data-Intensive Applications*, 2nd edition, O'Reilly (2026) | The standard book on storage, batch and stream processing, and the trade-offs between them |
| L3 | Tony Chan, Gene Golub and Randall LeVeque, "Algorithms for computing the sample variance: analysis and recommendations", *The American Statistician* 37(3), 242–247 (1983) | Which ways of computing a variance, in one pass or from partial results, stay accurate |
| L4 | Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit*, 3rd edition, Wiley (2013) | Star schemas and dimensional modeling, including dimensions that change over time |
| L4 | Michael Armbrust and colleagues, "Delta Lake: high-performance ACID table storage over cloud object stores", *Proceedings of the VLDB Endowment* 13(12), 3411–3424 (2020) | How a transaction log over Parquet files gives transactions and time travel |
| L4 | Michael Armbrust, Ali Ghodsi, Reynold Xin and Matei Zaharia, "Lakehouse: a new generation of open platforms that unify data warehousing and advanced analytics", CIDR 2021 | The argument for the lakehouse design |
| L4 | Tyler Akidau and colleagues, "The Dataflow Model: a practical approach to balancing correctness, latency, and cost in massive-scale, unbounded, out-of-order data processing", *Proceedings of the VLDB Endowment* 8(12), 1792–1803 (2015) | Event time, windows, watermarks and the handling of late data |
| L4 | Sebastian Schelter and colleagues, "Automating large-scale data quality verification", *Proceedings of the VLDB Endowment* 11(12), 1781–1794 (2018) | Unit tests for data, and anomaly detection on their results over time |
| L5 | Eric Breck, Neoklis Polyzotis, Sudip Roy, Steven Whang and Martin Zinkevich, "Data validation for machine learning", SysML 2019 | How Google validates training and serving data in its machine learning pipelines |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.7 Labeling and annotation](07-labeling-and-annotation.md) · [3.9 Data responsibility →](09-data-responsibility.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
