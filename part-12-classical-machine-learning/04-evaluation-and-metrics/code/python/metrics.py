"""Classification and regression metrics from their definitions, checked against scikit-learn.

Three test beds, all scored out of fold (every prediction comes from a model that did not
see that example): breast-cancer tumours (binary), handwritten digits (ten classes) and
diabetes progression (regression). The functions are reused by curves.py and uncertainty.py.
"""

import numpy as np
from scipy.stats import rankdata
from sklearn import metrics as skm
from sklearn.calibration import calibration_curve
from sklearn.datasets import load_breast_cancer, load_diabetes, load_digits
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

Array = np.ndarray


def counts(y: Array, y_hat: Array) -> tuple[int, int, int, int]:
    """TP, FP, FN, TN for 0/1 labels and 0/1 decisions."""
    tp = int(np.sum((y_hat == 1) & (y == 1)))
    fp = int(np.sum((y_hat == 1) & (y == 0)))
    fn = int(np.sum((y_hat == 0) & (y == 1)))
    return tp, fp, fn, len(y) - tp - fp - fn


def precision_recall_f1(y: Array, y_hat: Array) -> tuple[float, float, float]:
    tp, fp, fn, _ = counts(y, y_hat)
    return tp / (tp + fp), tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)


def mcc(y: Array, y_hat: Array) -> float:
    tp, fp, fn, tn = counts(y, y_hat)
    return (tp * tn - fp * fn) / np.sqrt(
        float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    )


def threshold_counts(y: Array, s: Array) -> tuple[Array, Array, Array]:
    """Cumulative TP and FP counts with the threshold at each distinct score, highest first."""
    order = np.argsort(-s, kind="mergesort")
    s_sorted, y_sorted = s[order], y[order]
    # keep one point per distinct score: the last position of each run of ties
    last_of_tie = np.r_[np.diff(s_sorted) != 0, True]
    tps = np.cumsum(y_sorted)[last_of_tie]
    fps = np.cumsum(1 - y_sorted)[last_of_tie]
    return tps, fps, s_sorted[last_of_tie]


def roc_points(y: Array, s: Array) -> tuple[Array, Array]:
    tps, fps, _ = threshold_counts(y, s)
    return np.r_[0.0, fps / fps[-1]], np.r_[0.0, tps / tps[-1]]


def auc_trapezoid(x: Array, y: Array) -> float:
    return float(np.sum(np.diff(x) * (y[1:] + y[:-1]) / 2))


def auc_rank(y: Array, s: Array) -> float:
    """Mann-Whitney: the share of (positive, negative) pairs ranked correctly, ties half."""
    ranks = rankdata(s)  # average ranks for ties
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    return float((ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def average_precision(y: Array, s: Array) -> float:
    tps, fps, _ = threshold_counts(y, s)
    precision = tps / (tps + fps)
    recall = tps / tps[-1]
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def log_loss(y: Array, p: Array) -> float:
    eps = np.finfo(float).eps
    p = np.clip(p, eps, 1 - eps)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def brier(y: Array, p: Array) -> float:
    return float(np.mean((p - y) ** 2))


def ece(y: Array, p: Array, n_bins: int = 10) -> float:
    """Expected calibration error with equal-width bins on [0, 1]."""
    bins = np.minimum((p * n_bins).astype(int), n_bins - 1)
    total = 0.0
    for b in range(n_bins):
        in_bin = bins == b
        if in_bin.any():
            total += in_bin.mean() * abs(y[in_bin].mean() - p[in_bin].mean())
    return total


def f1_averages(y: Array, y_hat: Array, k: int) -> tuple[float, float, float]:
    """Macro, support-weighted and micro F1 over k classes, one class against the rest."""
    tp = np.array([np.sum((y_hat == c) & (y == c)) for c in range(k)])
    fp = np.array([np.sum((y_hat == c) & (y != c)) for c in range(k)])
    fn = np.array([np.sum((y_hat != c) & (y == c)) for c in range(k)])
    f1 = 2 * tp / (2 * tp + fp + fn)
    support = tp + fn
    micro = 2 * tp.sum() / (2 * tp.sum() + fp.sum() + fn.sum())
    return float(f1.mean()), float(np.sum(f1 * support) / support.sum()), float(micro)


def regression_errors(y: Array, y_hat: Array) -> tuple[float, float, float, float]:
    r = y - y_hat
    mae = float(np.mean(np.abs(r)))
    rmse = float(np.sqrt(np.mean(r**2)))
    r2 = float(1 - np.sum(r**2) / np.sum((y - y.mean()) ** 2))
    mape = float(np.mean(np.abs(r) / np.abs(y)))
    return mae, rmse, r2, mape


def check(name: str, ours: float, theirs: float) -> None:
    print(f"  {name:28s} {ours:10.6f} {theirs:10.6f}   diff {abs(ours - theirs):.1e}")


def main() -> None:
    header = f"  {'metric':28s} {'ours':>10s} {'sklearn':>10s}"

    # Binary: breast cancer, malignant = 1, logistic regression probabilities out of fold.
    X, target = load_breast_cancer(return_X_y=True)
    y = (target == 0).astype(int)
    model = make_pipeline(StandardScaler(), LogisticRegression())
    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    p = cross_val_predict(model, X, y, cv=folds, method="predict_proba")[:, 1]
    y_hat = (p >= 0.5).astype(int)
    tp, fp, fn, tn = counts(y, y_hat)
    print(
        f"breast cancer: {len(y)} tumours, {y.sum()} malignant; 5-fold out-of-fold probabilities"
    )
    print(f"threshold 0.5: TP {tp}, FP {fp}, FN {fn}, TN {tn}")
    print(header)
    prec, rec, f1 = precision_recall_f1(y, y_hat)
    check("accuracy", (tp + tn) / len(y), skm.accuracy_score(y, y_hat))
    check("precision", prec, skm.precision_score(y, y_hat))
    check("recall", rec, skm.recall_score(y, y_hat))
    check("F1", f1, skm.f1_score(y, y_hat))
    check("MCC", mcc(y, y_hat), skm.matthews_corrcoef(y, y_hat))
    fpr, tpr = roc_points(y, p)
    check("ROC AUC (trapezoid)", auc_trapezoid(fpr, tpr), skm.roc_auc_score(y, p))
    check("ROC AUC (rank-sum)", auc_rank(y, p), skm.roc_auc_score(y, p))
    check(
        "average precision", average_precision(y, p), skm.average_precision_score(y, p)
    )
    check("log loss", log_loss(y, p), skm.log_loss(y, p))
    check("Brier score", brier(y, p), skm.brier_score_loss(y, p))
    prob_true, prob_pred = calibration_curve(y, p, n_bins=10, strategy="uniform")
    nonempty = np.histogram(p, bins=np.linspace(0, 1, 11))[0]
    nonempty = nonempty[nonempty > 0] / len(p)
    check(
        "ECE (10 bins)",
        ece(y, p),
        float(np.sum(nonempty * np.abs(prob_true - prob_pred))),
    )

    # Ten classes: digits, multinomial logistic regression, out of fold.
    Xd, yd = load_digits(return_X_y=True)
    model_d = make_pipeline(StandardScaler(), LogisticRegression())
    probs = cross_val_predict(model_d, Xd, yd, cv=folds, method="predict_proba")
    yd_hat = probs.argmax(axis=1)
    macro, weighted, micro = f1_averages(yd, yd_hat, 10)
    print(f"\ndigits: {len(yd)} images, 10 classes; 5-fold out-of-fold probabilities")
    print(header)
    check("accuracy", float(np.mean(yd_hat == yd)), skm.accuracy_score(yd, yd_hat))
    check("F1 macro", macro, skm.f1_score(yd, yd_hat, average="macro"))
    check("F1 weighted", weighted, skm.f1_score(yd, yd_hat, average="weighted"))
    check("F1 micro (= accuracy)", micro, skm.f1_score(yd, yd_hat, average="micro"))
    ovr = float(
        np.mean([auc_rank((yd == c).astype(int), probs[:, c]) for c in range(10)])
    )
    check(
        "ROC AUC one-vs-rest, macro",
        ovr,
        skm.roc_auc_score(yd, probs, multi_class="ovr"),
    )
    ll = float(-np.mean(np.log(np.clip(probs[np.arange(len(yd)), yd], 1e-15, 1))))
    check("log loss", ll, skm.log_loss(yd, probs))
    top2 = float(
        np.mean((np.argsort(-probs, axis=1)[:, :2] == yd[:, None]).any(axis=1))
    )
    check("top-2 accuracy", top2, skm.top_k_accuracy_score(yd, probs, k=2))

    # Regression: diabetes progression, least squares, out of fold.
    Xr, yr = load_diabetes(return_X_y=True)
    yr_hat = cross_val_predict(
        LinearRegression(), Xr, yr, cv=KFold(10, shuffle=True, random_state=0)
    )
    mae, rmse, r2, mape = regression_errors(yr, yr_hat)
    print(
        f"\ndiabetes: {len(yr)} patients; least squares, 10-fold out-of-fold predictions"
    )
    print(header)
    check("MAE", mae, skm.mean_absolute_error(yr, yr_hat))
    check("RMSE", rmse, skm.root_mean_squared_error(yr, yr_hat))
    check("R^2", r2, skm.r2_score(yr, yr_hat))
    check("MAPE", mape, skm.mean_absolute_percentage_error(yr, yr_hat))
    print(
        f"  always predicting the overall mean: MAE {np.mean(np.abs(yr - yr.mean())):.2f}, "
        f"RMSE {np.std(yr):.2f}"
    )


if __name__ == "__main__":
    main()
