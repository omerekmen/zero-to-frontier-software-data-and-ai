"""Which detector is the best? Eight detectors on 47 tables with known anomalies. The labels
are used only to mark the result."""

import numpy as np
import pandas as pd
from scipy.stats import rankdata, wilcoxon
from sklearn.metrics import average_precision_score, roc_auc_score

import data
from detectors import DETECTORS

rows = []
for name in data.names():
    x, strange = data.table(name)
    z = data.standardize(x)
    for detector, score in DETECTORS.items():
        s = score(z, z)
        auc, precision = roc_auc_score(strange, s), average_precision_score(strange, s)
        rows.append(
            (name, len(z), z.shape[1], strange.mean(), detector, auc, precision)
        )
result = pd.DataFrame(
    rows, columns=["table", "rows", "columns", "share", "detector", "auc", "ap"]
)
result.round(4).to_csv("tables.csv", index=False)

auc = result.pivot(index="table", columns="detector", values="auc")[list(DETECTORS)]
precision = result.pivot(index="table", columns="detector", values="ap")[
    list(DETECTORS)
]
facts = result.drop_duplicates("table").set_index("table")
print(
    f"{len(auc)} tables, {facts['columns'].min()} to {facts['columns'].max()} columns,",
    end="",
)
print(f" {facts['share'].min():.2%} to {facts['share'].max():.0%} anomalies")
summary = pd.DataFrame({"AUC": auc.mean(), "precision": precision.mean()})
summary["rank"] = np.apply_along_axis(rankdata, 1, -auc.to_numpy()).mean(0)
summary["best in"] = auc.eq(auc.max(axis=1), axis=0).sum()
top = str(summary["AUC"].idxmax())
others = [name for name in auc if name != top]
summary["behind in"] = auc.lt(auc[top], axis=0).sum()
summary["p-value"] = pd.Series({n: wilcoxon(auc[top], auc[n]).pvalue for n in others})
print(summary.round({"AUC": 3, "precision": 3, "rank": 2, "p-value": 4}).to_string())
print(f"best detector of each table {auc.max(axis=1).mean():.3f}", end="")
print(
    f", worst {auc.min(axis=1).mean():.3f}, share of anomalies {facts['share'].mean():.3f}"
)
print(f"tables where no detector reaches 0.6: {(auc.max(axis=1) < 0.6).sum()}")
print(f"tables where all are above 0.9: {(auc.min(axis=1) > 0.9).sum()}")
chosen = ["16_http", "32_shuttle", "20_letter", "1_ALOI", "37_Stamps", "39_vertebral"]
print("\n" + auc.loc[chosen].round(2).to_string())
