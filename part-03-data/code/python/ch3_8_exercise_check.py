"""Chapter 3.8: numbers for the exercise answer sketches."""

import contextlib
import importlib
import io
import shutil
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType

import numpy as np
import polars as pl
from sklearn.ensemble import (  # type: ignore[import-untyped]
    HistGradientBoostingClassifier,
)
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_8_table import Conflict, Table


def quiet_import(name: str) -> ModuleType:
    """Run a layer's script as a module, without its printing, to reuse its data and functions."""
    with contextlib.redirect_stdout(io.StringIO()):
        return importlib.import_module(name)


# L3.1: rerun a step when an input is newer than its output, as make does
pipe = quiet_import("ch3_8_pipeline")
Step = Callable[[list[Path]], pl.DataFrame]


class MtimeRunner:
    def __init__(self) -> None:
        self.ran = {"clean": 0, "daily": 0, "features": 0}

    def step(self, name: str, fn: Step, inputs: list[Path], output: Path) -> None:
        if output.exists() and all(
            p.stat().st_mtime_ns <= output.stat().st_mtime_ns for p in inputs
        ):
            return
        pipe.write_atomic(fn(inputs), output)
        self.ran[name] += 1


def run_by_time(clean_fn: Step) -> str:
    runner = MtimeRunner()
    days = sorted(p.stem for p in pipe.LANDING.glob("*.csv"))
    for day in days:
        cleaned = pipe.ROOT / "clean" / f"{day}.parquet"
        runner.step("clean", clean_fn, [pipe.LANDING / f"{day}.csv"], cleaned)
        summary = pipe.ROOT / "daily" / f"{day}.parquet"
        runner.step("daily", pipe.daily, [cleaned], summary)
    daily = [pipe.ROOT / "daily" / f"{d}.parquet" for d in days]
    runner.step("features", pipe.features, daily, pipe.ROOT / "features.parquet")
    return " ".join(str(v) for v in runner.ran.values())


shutil.rmtree(pipe.ROOT)
pipe.LANDING.mkdir(parents=True)
print("L3.1 steps rerun (clean daily features) when judged by modification times:")
pipe.deliver(pipe.rides, 1, 60)
print(f"     days 1-60 delivered              {run_by_time(pipe.clean)}")
print(f"     nothing changed                  {run_by_time(pipe.clean)}")
pipe.deliver(pipe.rides, 61, 62)
print(f"     days 61-62 delivered             {run_by_time(pipe.clean)}")
day10 = pipe.LANDING / "2026-01-10.csv"
fixed = pl.read_csv(day10, try_parse_dates=True)
fixed.with_columns(
    fare_eur=pl.when(pl.int_range(pl.len()) == 0).then(9.99).otherwise("fare_eur")
).write_csv(day10)
print(f"     day 10 re-sent, one fare fixed   {run_by_time(pipe.clean)}")
day10.write_bytes(day10.read_bytes())
print(f"     day 10 re-sent unchanged         {run_by_time(pipe.clean)}")
print(f"     new cleaning rule (over 35 km)   {run_by_time(pipe.clean_v2)}")

# L3.2: the standard deviation of fares, from partial results of the 150 files
parts = sorted(Path("data/big/parts").rglob("*.parquet"))
fares = [pl.read_parquet(f, columns=["fare_eur"])["fare_eur"].to_numpy() for f in parts]
exact = np.concatenate(fares).std()
n = sum(len(x) for x in fares)
s, q = sum(x.sum() for x in fares), sum((x**2).sum() for x in fares)
from_sums = np.sqrt(q / n - (s / n) ** 2)
count, mean, m2 = 0, 0.0, 0.0  # Chan et al.: merge counts, means and squared deviations
for x in fares:
    nb, mb, m2b = len(x), x.mean(), ((x - x.mean()) ** 2).sum()
    delta = mb - mean
    mean += delta * nb / (count + nb)
    m2 += m2b + delta**2 * count * nb / (count + nb)
    count += nb
print("L3.2 standard deviation of the fare:")
print(f"     exact {exact:.12f}")
print(f"     from sums and sums of squares {from_sums:.12f}")
print(f"     merging counts, means and squared deviations {np.sqrt(m2 / count):.12f}")
print(
    f"     mean of the 150 standard deviations {np.mean([x.std() for x in fares]):.12f}"
)

# L4.3: update a window's result when a late event comes, instead of dropping the event
st = quiet_import("ch3_8_streaming")
print("L4.3 allowed delay   updates sent   windows updated   exactly right at the end")
for allowed in [0, 60, 300]:
    results, _ = st.run(st.stream, allowed)
    closed = {k: list(v[:2]) for k, v in results.items()}
    # Replay: events the watermark had passed become updates of a finished window
    watermark, updates, touched = -(10**12), 0, set()
    final = {k: [0, 0] for k in st.truth}
    for _, t, city, cents in st.stream:
        start = t - t % st.WINDOW
        if start + st.WINDOW <= watermark:
            updates += 1
            touched.add((start, city))
        final[start, city][0] += 1
        final[start, city][1] += cents
        watermark = max(watermark, t - allowed)
    right = sum(final[k] == list(v) for k, v in st.truth.items()) / len(st.truth)
    print(
        f"     {allowed:>4} s {updates:16,} {len(touched) / len(st.truth):17.1%} {right:16.1%}"
    )
    assert all(closed.get(k, [0, 0]) == final[k] for k in st.truth if k not in touched)

# L4.4: a compaction and a delete start from the same version
root = Path("data/lake/exercise")
shutil.rmtree(root, ignore_errors=True)
rides = pl.read_parquet("data/rides.parquet")
seville_day = (pl.col("city") == "Seville") & (
    pl.col("start").dt.date() == date(2026, 3, 15)
)
for blind in [True, False]:
    shutil.rmtree(root, ignore_errors=True)
    t = Table(root)
    for m in [1, 2, 3]:
        t.append(rides.filter(pl.col("start").dt.month() == m))
    base = t.version()
    # Job B prepares its delete: rewrite the files with rows to delete
    remove = [
        f for f in t.files(base) if pl.read_parquet(root / f).filter(seville_day).height
    ]
    add = [t.write_file(pl.read_parquet(root / f).filter(~seville_day)) for f in remove]
    t.compact()  # job A commits first
    try:
        t.commit(base, add, remove, "delete")
    except Conflict:
        if blind:
            t.commit(
                t.version(), add, remove, "delete"
            )  # same files, new version number
        else:
            t.delete(seville_day)  # redo the delete against what is there now
    table = t.read()
    dupes = table.height - table["ride_id"].n_unique()
    left = table.filter(seville_day).height
    how = "commit B's files again" if blind else "redo B's delete      "
    print(
        f"L4.4 {how} {table.height:,} rows, {dupes:,} duplicates, {left} rows to delete left"
    )

# L4.5: how far each day's mean distance and fare are from the last 14 accepted days
q = quiet_import("ch3_8_quality")
accepted: list[pl.DataFrame] = []
seen = pl.Series("ride_id", [], dtype=pl.Int64)
scores: dict[int, tuple[str, float]] = {}
for n in range(1, 91):
    day = date(2026, 1, 1) + timedelta(days=n - 1)
    what, batch = q.incident(n, day, q.batch_for(day))
    if len(accepted) >= 14:
        past = accepted[-14:]
        fired = q.run_checks(batch, day, past, seen)
        if "schema" not in fired:
            z = 0.0
            for col in ["distance_km", "fare_eur"]:
                means = np.array([p[col].to_numpy().mean() for p in past])
                z = max(
                    z,
                    abs(np.nanmean(batch[col].to_numpy()) - means.mean()) / means.std(),
                )
            scores[n] = (what, z)
        if fired:
            continue
    accepted.append(batch)
    seen = pl.concat([seen, batch["ride_id"]])
print("L4.5 drift threshold   false alarms   incident days over it")
for k in [3, 4, 5, 6, 8]:
    alarms = sum(z > k for what, z in scores.values() if not what)
    caught = [str(n) for n, (what, z) in scores.items() if what and z > k]
    print(f"     {k} sd {alarms:21d}   {', '.join(caught)}")
normal = sorted(z for what, z in scores.values() if not what)
print(f"     largest on normal days: {normal[-1]:.2f}, {normal[-2]:.2f} sd")

# L4.6: the Rust and Python stream processors
py = Path("ch3_8_streaming.out").read_text().splitlines()
rs = Path("../rust/ch3_8/main.out").read_text().splitlines()
py_table, rs_table = py[4:11], rs[1:8]
print(f"L4.6 Rust and Python tables identical: {py_table == rs_table}")
print(f"     {py[-1][3:]}")
print(f"     {rs[-1]}")

# L5.7: the training set before and after the correction to week 11
pit = quiet_import("ch3_8_point_in_time")
old, new = pit.build(pit.version), pit.build(pit.table.version())
changed = old.join(new, on=["rider", "week"], suffix="_new").filter(
    pl.any_horizontal(
        pl.col(c).ne_missing(pl.col(f"{c}_new")) for c in ["rides", "last", "fare"]
    )
)
print(f"L5.7 rows that differ: {changed.height:,} of {old.height:,}")
for name, train in [("version 25", old), (f"version {pit.table.version()}", new)]:
    model = HistGradientBoostingClassifier(random_state=0).fit(
        train[pit.COLS], train["churned"]
    )
    auc = roc_auc_score(
        pit.real["churned"], model.predict_proba(pit.real[pit.COLS])[:, 1]
    )
    print(f"     trained on {name}: production AUC {auc:.4f}")
print(f"     cutoff weeks with changed rows: {sorted(changed['week'].unique())}")
