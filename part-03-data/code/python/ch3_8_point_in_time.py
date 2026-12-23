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
