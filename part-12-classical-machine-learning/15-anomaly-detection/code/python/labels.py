"""What is one labelled anomaly worth? 21 tables with at least 200 anomalies. Half of the rows
for training; a few of its anomalies are labelled, the others pass for normal rows."""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

import data
from detectors import DETECTORS

type Array = np.ndarray

KNOWN = (1, 3, 10, 30, 100)
REPEATS = 3


def linear(x: Array, label: Array, new: Array) -> Array:
    model = LogisticRegression(alpha=10, class_weight="balanced", max_iter=1000)
    return model.fit(x, label).decision_function(new)


def trees(x: Array, label: Array, new: Array) -> Array:
    model = RandomForestClassifier(
        200, class_weight="balanced", n_jobs=2, random_state=0
    )
    return model.fit(x, label).predict_proba(new)[:, 1]


lines = []
for name in data.names():
    x, strange = data.table(name)
    if strange.sum() < 200 or x.shape[1] > 200:
        continue
    for repeat in range(REPEATS):
        rng = np.random.default_rng(repeat)
        rows = rng.permutation(len(x))
        train, test = rows[: len(x) // 2], rows[len(x) // 2 :]
        z, z_test = data.standardize(x[train]), data.standardize(x[test], x[train])
        for detector in ("isolation forest", "20th neighbour", "8 random rows"):
            s = DETECTORS[detector](z, z_test)
            ap = average_precision_score(strange[test], s)
            lines.append((name, repeat, detector, 0, ap))
        cases = rng.permutation(np.flatnonzero(strange[train]))
        for known in KNOWN:
            label = np.zeros(len(train), int)
            label[cases[:known]] = 1
            for method in (linear, trees):
                ap = average_precision_score(strange[test], method(z, label, z_test))
                lines.append((name, repeat, method.__name__, known, ap))
table = pd.DataFrame(lines, columns=["table", "repeat", "method", "known", "ap"])
print(
    f"{table['table'].nunique()} tables, {REPEATS} random halves each, average precision"
)
mean = table.groupby(["method", "known"])["ap"].mean().unstack().round(3)
print(mean.to_string(na_rep=""))
best = table[table["known"] == 0].groupby(["table", "method"])["ap"].mean().unstack()
for kind in ("linear", "trees"):
    wins = []
    for known in KNOWN:
        chosen = table[(table["method"] == kind) & (table["known"] == known)]
        ap = chosen.groupby("table")["ap"].mean()
        wins.append(f"{known}: {(ap > best['isolation forest']).sum()}")
    print(
        f"{kind} better than the isolation forest, tables by labels  ",
        ", ".join(wins),
    )
mean.T.reset_index().to_csv("labels.csv", index=False)
