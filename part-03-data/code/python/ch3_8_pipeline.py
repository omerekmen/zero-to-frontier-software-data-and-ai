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
