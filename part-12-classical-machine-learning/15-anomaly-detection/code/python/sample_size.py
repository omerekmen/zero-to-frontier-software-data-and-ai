"""How many random rows does it take? Mean AUC over the 47 tables for the distance to the
nearest of m random rows, averaged over some number of draws."""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

import data
import few

SETTINGS = [(rows, 100) for rows in (2, 4, 8, 16, 32, 64, 128)]
SETTINGS += [(8, draws) for draws in (1, 3, 10, 30, 300)]
found: dict[tuple[int, int], list[tuple[float, float]]] = {s: [] for s in SETTINGS}
for name in data.names():
    x, strange = data.table(name)
    z = data.standardize(x)
    for rows, draws in SETTINGS:
        s = few.score(z, z, min(rows, len(z) // 2), draws)
        value = roc_auc_score(strange, s), average_precision_score(strange, s)
        found[rows, draws].append(value)
print("rows  draws    AUC  precision")
lines = []
for (rows, draws), values in found.items():
    auc, precision = np.mean(values, axis=0)
    print(f"{rows:4}{draws:7}{auc:7.3f}{precision:11.3f}")
    lines.append((rows, draws, auc, precision))
table = pd.DataFrame(lines, columns=["rows", "draws", "auc", "ap"])
table.round(4).to_csv("sample_size.csv", index=False)
