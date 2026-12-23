"""Card fraud with a limited number of alarms. 284,807 payments in order of time: the first
half for training, the second half with 223 frauds as a test."""

import numpy as np
import xgboost as xgb
from sklearn.metrics import average_precision_score, roc_auc_score

import data
from detectors import DETECTORS

type Array = np.ndarray

x, fraud = data.table("13_fraud", limit=None)
half = len(x) // 2
z, new = data.standardize(x[:half]), data.standardize(x[half:], x[:half])
late = fraud[half:]
print(f"{len(x):,} payments; frauds: {fraud[:half].sum()} in the first half,", end="")
print(f" {late.sum()} in the second")
print(f"{'':36}{'AUC':>6}{'precision':>11}   frauds among the first 100, 1,000, 10,000")


def report(name: str, score: Array) -> None:
    order = np.argsort(-score, kind="stable")
    counts = [int(late[order[:k]].sum()) for k in (100, 1000, 10_000)]
    values = (
        f"{roc_auc_score(late, score):6.3f}{average_precision_score(late, score):11.3f}"
    )
    print(f"{name:36}{values}{counts[0]:15}{counts[1]:7}{counts[2]:8}", flush=True)


for name in ("tails", "Mahalanobis", "isolation forest", "8 random rows"):
    report(name, DETECTORS[name](z, new))
report("the amount of money", x[half:, -1])

settings = {"objective": "binary:logistic", "max_depth": 4, "eta": 0.1, "nthread": 2}
settings |= {"subsample": 0.8, "colsample_bytree": 0.8}
known = np.flatnonzero(fraud[:half])
for count in (10, 30, 100, len(known)):
    precision, first = [], []
    for repeat in range(5 if count < len(known) else 1):
        label = np.zeros(half)
        label[np.random.default_rng(repeat).choice(known, count, replace=False)] = 1
        model = xgb.train(settings, xgb.DMatrix(x[:half], label), 200)
        score = model.predict(xgb.DMatrix(x[half:]), output_margin=True)
        precision.append(average_precision_score(late, score))
        first.append(int(late[np.argsort(-score)[:100]].sum()))
    if count == len(known):
        report(f"boosted trees, all {count} labels", score)
    else:
        print(f"boosted trees, {count} labels, five draws: precision", end="")
        print(f" {min(precision):.3f} to {max(precision):.3f}", end="")
        print(f", first 100: {min(first)} to {max(first)}", flush=True)
