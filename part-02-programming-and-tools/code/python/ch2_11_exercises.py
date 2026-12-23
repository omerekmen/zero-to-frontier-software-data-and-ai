"""Chapter 2.11: checks for the exercises. Run inside the project's environment:
uv run --project ../ridefare python ch2_11_exercises.py
"""

import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import polars as pl
from hypothesis import given, settings
from hypothesis import strategies as st
from ridefare.config import load_config
from ridefare.data import CITIES, load_rides, validate
from ridefare.model import FareModel
from ridefare.train import git_commit, run

PROJECT = Path("../ridefare").resolve()
CONFIG = PROJECT / "configs" / "base.toml"
rides = load_rides(Path("data/rides.csv"))

# L3.1 How many rides would a 20 km limit flag?
long = rides.filter(pl.col("distance_km") > 20)
print(
    f"1. rides over 20 km: {long.height:,} ({long.height / rides.height:.2%}); longest {rides['distance_km'].max()!r} km"
)
per_km = float(np.mean(long["fare_eur"].to_numpy() / long["distance_km"].to_numpy()))
print(
    f"   their mean fare per km, {per_km:.3f} euros, is close to the tariff's prices per km"
)

# L3.2 A property test of saving and loading, for any coefficients
found: list[object] = []


@settings(max_examples=200, database=None, derandomize=True)
@given(st.lists(st.floats(), min_size=10, max_size=10))
def save_load(coef: list[float]) -> None:
    model = FareModel(
        dict(zip(CITIES, coef[:5], strict=True)),
        dict(zip(CITIES, coef[5:], strict=True)),
    )
    with tempfile.TemporaryDirectory() as d:
        model.save(Path(d) / "m.json")
        assert FareModel.load(Path(d) / "m.json") == model


try:
    save_load()
    print("2. no counterexample")
except AssertionError:
    model = FareModel(dict.fromkeys(CITIES, math.nan), dict.fromkeys(CITIES, 0.0))
    with tempfile.TemporaryDirectory() as d:
        model.save(Path(d) / "m.json")
        text = (Path(d) / "m.json").read_text().split()[4].rstrip(",")
        same = FareModel.load(Path(d) / "m.json") == model
    print(
        f"2. a model with NaN coefficients is written as {text} and loads unequal: {not same}"
    )

# L4.3 How much does the test error move with the seed alone?
out = Path(tempfile.mkdtemp())
errors = [
    run(load_config(CONFIG, seed=s, out_dir=str(out)))["metrics"]["test_rmse"]
    for s in range(10)
]
print(
    f"3. test RMSE over seeds 0-9: min {min(errors):.6f}, max {max(errors):.6f}, spread {max(errors) - min(errors):.6f}"
)

# L4.4 Madrid's price per km rises by 10%: which check notices?
madrid = pl.col("city") == "Madrid"
changed = rides.with_columns(
    pl.when(madrid)
    .then((pl.col("fare_eur") + 0.10 * 1.10 * pl.col("distance_km")).round(2))
    .otherwise("fare_eur")
    .alias("fare_eur")
)
path = out / "rides_madrid.csv"
changed.write_csv(path)
before = run(load_config(CONFIG, out_dir=str(out)))
after = run(load_config(CONFIG, data=str(path), out_dir=str(out)))
old = FareModel.load(out / before["run_id"] / "model.json")
new = FareModel.load(out / after["run_id"] / "model.json")
moved = {c: round(new.per_km[c] - old.per_km[c], 4) for c in CITIES}
print(
    f"4. validation problems: {validate(changed)}; test RMSE {before['metrics']['test_rmse']} -> {after['metrics']['test_rmse']}"
)
print(f"   change in price per km against the previous model: {moved}")

# L5.5 The same project in another directory, next to the original
copy = PROJECT.parent / "ridefare_copy"
shutil.copytree(
    PROJECT, copy, ignore=shutil.ignore_patterns(".venv", "runs", ".*_cache")
)
here = run(load_config(CONFIG))
there = run(load_config(copy / "configs" / "base.toml"))
shutil.rmtree(copy)
diff = sorted(k for k in here["config"] if here["config"][k] != there["config"][k])
same = here["metrics"] == there["metrics"]
print(f"5. run ids {here['run_id']} and {there['run_id']}; metrics equal: {same}")
print(f"   config entries that differ: {diff}")

# L5.6 The branches of git_commit that coverage showed untested
print(f"6. outside a repository: {git_commit(Path(tempfile.mkdtemp()))!r}")
saved = os.environ["PATH"]
os.environ["PATH"] = ""
print(f"   with git missing from PATH: {git_commit(PROJECT)!r}")
os.environ["PATH"] = saved
print(
    f"   in the project: {git_commit(PROJECT)!r}; git status clean: {subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=PROJECT, capture_output=True, text=True, check=False).stdout == ''}"
)
np.testing.assert_equal(len(errors), 10)
