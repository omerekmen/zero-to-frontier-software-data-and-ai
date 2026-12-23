"""ROC and precision-recall curves for a rare outcome, and what prevalence does to them.

RAND Health Insurance Experiment: predict a year with 10 or more doctor visits (5.7% of
person-years) from nine features, by logistic regression scored out of fold. The same scores
are then evaluated on two resampled test sets, one with 50% positives and one with 1%.
Writes curves.csv for the chart.
"""

import numpy as np
import statsmodels.api as sm
from sklearn import metrics as skm
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from metrics import auc_rank, average_precision, counts, threshold_counts

df = sm.datasets.randhie.load_pandas().data
y = (df["mdvis"] >= 10).to_numpy(dtype=int)
X = df.drop(columns="mdvis").to_numpy(dtype=float)
model = make_pipeline(StandardScaler(), LogisticRegression())
folds = StratifiedKFold(5, shuffle=True, random_state=0)
s = cross_val_predict(model, X, y, cv=folds, method="predict_proba")[:, 1]
pi = y.mean()
print(f"{len(y)} person-years, {y.sum()} with 10+ visits: prevalence {pi:.4f}")

y_hat = (s >= 0.5).astype(int)
tp, fp, fn, tn = counts(y, y_hat)
print(
    f"threshold 0.5: TP {tp}, FP {fp}, FN {fn}, TN {tn}; accuracy {(tp + tn) / len(y):.4f}"
)
print(f"always 'no': accuracy {1 - pi:.4f}")
print(f"highest predicted probability {s.max():.3f}; mean {s.mean():.4f}")

# Three test sets with the same scores: as observed, 50% positives, 1% positives.
rng = np.random.default_rng(0)
pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
balanced = np.r_[pos, rng.choice(neg, size=len(pos), replace=False)]
n_rare = round(len(neg) * 0.01 / 0.99)
rare = np.r_[rng.choice(pos, size=n_rare, replace=False), neg]
sets = {"observed": np.arange(len(y)), "50% positive": balanced, "1% positive": rare}

grid = np.linspace(0, 1, 101)
columns: dict[str, np.ndarray] = {}
print("\ntest set        n    positives   ROC AUC   average precision")
for name, idx in sets.items():
    yy, ss = y[idx], s[idx]
    tps, fps, _ = threshold_counts(yy, ss)
    tpr, fpr = tps / tps[-1], fps / fps[-1]
    precision = tps / (tps + fps)
    # ROC: the best recall reachable at each false positive rate.
    # PR: the precision at the first threshold where recall reaches r.
    columns[f"roc_{name}"] = np.array([tpr[fpr <= x].max(initial=0.0) for x in grid])
    columns[f"pr_{name}"] = np.array([precision[np.argmax(tpr >= r)] for r in grid])
    print(
        f"{name:13s} {len(yy):6d} {yy.mean():10.4f} {auc_rank(yy, ss):9.4f}"
        f" {average_precision(yy, ss):12.4f}  (sklearn {skm.roc_auc_score(yy, ss):.4f},"
        f" {skm.average_precision_score(yy, ss):.4f})"
    )

# Precision at one threshold, measured and predicted from recall, FPR and prevalence alone.
t = float(np.quantile(s, 0.9))  # flag the top 10% of the observed set
tpr_t = np.mean(s[y == 1] >= t)
fpr_t = np.mean(s[y == 0] >= t)
print(
    f"\nflag the top 10% (threshold {t:.4f}): recall {tpr_t:.4f}, false positive rate {fpr_t:.4f}"
)
print("test set       precision measured   predicted by TPR*pi / (TPR*pi + FPR*(1-pi))")
for name, idx in sets.items():
    yy, ss = y[idx], s[idx]
    measured = np.sum((ss >= t) & (yy == 1)) / np.sum(ss >= t)
    p_set = yy.mean()
    predicted = tpr_t * p_set / (tpr_t * p_set + fpr_t * (1 - p_set))
    print(f"{name:13s} {measured:12.4f} {predicted:22.4f}")

with open("curves.csv", "w") as f:
    names = list(columns)
    f.write(
        "grid,"
        + ",".join(n.replace(" ", "_").replace("%", "pct") for n in names)
        + "\n"
    )
    f.writelines(
        f"{g:.2f}," + ",".join(f"{columns[n][i]:.4f}" for n in names) + "\n"
        for i, g in enumerate(grid)
    )
