"""Chapter 3.9, layer 5: erasing a person from a versioned table, and from a model (SISA)."""

import shutil
import time
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import (  # type: ignore[import-untyped]
    HistGradientBoostingClassifier,
)
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_8_table import Table

# 1. Rides of 50,000 riders in a versioned table; rider 4242 asks to be erased
rides = pl.read_parquet("data/rides.parquet").with_columns(
    rider=pl.col("ride_id") % 50_000
)
root = Path("data/lake/erasure")
shutil.rmtree(root, ignore_errors=True)
table = Table(root)
for m in [1, 2, 3]:
    table.append(rides.filter(pl.col("start").dt.month() == m))
before = table.version()
table.delete(pl.col("rider") == 4242)


def rows_of_4242(version: int) -> int:
    return table.read(version).filter(pl.col("rider") == 4242).height


print("1. rides of rider 4242 in each version of the table")
print(f"   before the request (version {before}): {rows_of_4242(before)}")
after = table.version()
print(f"   after the delete (version {after}): {rows_of_4242(after)}")
print(f"   ... but version {before} can still be read: {rows_of_4242(before)} rides")
removed = table.vacuum(keep_from=table.version())
files_left = sorted(root.glob("*.parquet"))
left = pl.read_parquet(files_left).filter(pl.col("rider") == 4242)
print(
    f"   after vacuum: {removed} files deleted, rides of 4242 in any file: {left.height}"
)

# 2. A model trained on riders must forget some of them
rng = np.random.default_rng(10)
n = 450_000
X = rng.normal(size=(n, 8))
logit = X[:, 0] - 0.8 * X[:, 1] + 0.6 * X[:, 2] * X[:, 3] + 0.5 * np.sin(2 * X[:, 4])
y = rng.random(n) < 1 / (1 + np.exp(-logit))
train, test = np.arange(400_000), np.arange(400_000, n)
SHARDS = 10
shard_of = rng.integers(0, SHARDS, len(train))  # each rider is in exactly one shard


def fit(rows: np.ndarray) -> HistGradientBoostingClassifier:
    model = HistGradientBoostingClassifier(early_stopping=False, random_state=0)
    return model.fit(X[rows], y[rows])


def timed_fit(rows: np.ndarray) -> tuple[HistGradientBoostingClassifier, float]:
    t0 = time.perf_counter()
    model = fit(rows)
    return model, time.perf_counter() - t0


whole, whole_sec = timed_fit(train)
shards = [timed_fit(train[shard_of == s]) for s in range(SHARDS)]
shard_sec = float(np.mean([sec for _, sec in shards]))


def sisa_predict(models: list[HistGradientBoostingClassifier]) -> np.ndarray:
    """The shards vote: the mean of their probabilities."""
    return np.mean([m.predict_proba(X[test])[:, 1] for m in models], axis=0)


auc_whole = roc_auc_score(y[test], whole.predict_proba(X[test])[:, 1])
auc_sisa = roc_auc_score(y[test], sisa_predict([m for m, _ in shards]))
print("2. one model against 10 shard models (SISA), 400,000 training riders")
print(f"   one model    test AUC {auc_whole:.3f}, training {whole_sec:5.2f} s")
print(f"   10 shards    test AUC {auc_sisa:.3f}, training {shard_sec:5.2f} s per shard")

# Forget one rider, then 100 riders: retrain only the shards that held them
for count in [1, 100]:
    gone = rng.choice(train, count, replace=False)
    keep = train[~np.isin(train, gone)]
    touched = np.unique(shard_of[np.isin(train, gone)])
    _, full_sec = timed_fit(keep)
    redo = sum(timed_fit(keep[shard_of[keep] == s])[1] for s in touched)
    print(
        f"   forget {count:3d}: retrain one model {full_sec:5.2f} s;"
        f" retrain {len(touched):2d} of {SHARDS} shards {redo:5.2f} s"
    )
