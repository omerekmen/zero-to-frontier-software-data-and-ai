"""Logistic regression in practice: all 30 breast-cancer features, a tuned penalty and a
threshold chosen from costs; then calibration, on a harder problem.

Writes reliability.csv for the calibration chart.
"""

import warnings

import numpy as np
import statsmodels.api as sm
from scipy.special import expit, logit
from sklearn.calibration import calibration_curve
from sklearn.datasets import load_breast_cancer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import brier_score_loss, confusion_matrix, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

data = load_breast_cancer()
X, y = data.data, (data.target == 0).astype(int)  # 1 = malignant
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=0
)
print(
    f"train {len(y_tr)} ({y_tr.mean():.1%} malignant), test {len(y_te)} ({y_te.mean():.1%})"
)

# 1. Scaling matters to the solver, not only to the penalty.
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always", ConvergenceWarning)
    raw = LogisticRegression().fit(X_tr, y_tr)
scaled = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)
print(
    f"\nraw features: {int(raw.n_iter_[0])} iterations, convergence warning: {bool(caught)}"
)
print(f"standardized: {int(scaled[-1].n_iter_[0])} iterations")

# 2. Tune the penalty by cross-validated log loss, inside a pipeline.
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
alphas = np.logspace(-3, 3, 25)
model = make_pipeline(
    StandardScaler(),
    LogisticRegressionCV(alphas=alphas, cv=cv, scoring="neg_log_loss", max_iter=10_000),
)
model.fit(X_tr, y_tr)
alpha = float(model[-1].alpha_)
p_te = model.predict_proba(X_te)[:, 1]
base = np.full_like(p_te, y_tr.mean())
print(f"\nchosen alpha = {alpha:.3g}")
print("                  log loss   Brier    accuracy  ROC AUC")
print(
    f"  prior only        {log_loss(y_te, base):.4f}   {brier_score_loss(y_te, base):.4f}"
    f"    {np.mean(y_te == 0):.4f}     0.5"
)
print(
    f"  logistic (tuned)  {log_loss(y_te, p_te):.4f}   {brier_score_loss(y_te, p_te):.4f}"
    f"    {np.mean((p_te > 0.5) == y_te):.4f}    {roc_auc_score(y_te, p_te):.4f}"
)
w = model[-1].coef_[0]
top = np.argsort(-np.abs(w))[:3]
print(
    "  largest weights: "
    + ", ".join(f"{data.feature_names[j]} {w[j]:+.2f}" for j in top)
)

# 3. A threshold from costs: missing a cancer costs 10 times a false alarm.
c_fp, c_fn = 1.0, 10.0
t_cost = c_fp / (c_fp + c_fn)
for t in (0.5, t_cost):
    tn, fp, fn, tp = confusion_matrix(y_te, (p_te >= t).astype(int)).ravel()
    print(
        f"\nthreshold {t:.3f}: missed cancers {fn}, false alarms {fp}, "
        f"caught {tp} of {tp + fn}; cost {c_fn * fn + c_fp * fp:.0f}"
    )

# 4. Calibration needs a harder problem: did a person see a doctor at all this year?
#    (RAND Health Insurance Experiment, 20,190 person-years, 9 features.)
df = sm.datasets.randhie.load_pandas().data
Xh = df.drop(columns="mdvis").to_numpy(dtype=float)
yh = (df["mdvis"] > 0).to_numpy(dtype=int)
n0, n1 = int((yh == 0).sum()), int((yh == 1).sum())
models = {
    "logistic": make_pipeline(StandardScaler(), LogisticRegression()),
    "balanced weights": make_pipeline(
        StandardScaler(), LogisticRegression(class_weight="balanced")
    ),
    "naive Bayes": GaussianNB(),
}
oof = {
    name: cross_val_predict(m, Xh, yh, cv=cv, method="predict_proba")[:, 1]
    for name, m in models.items()
}
# class_weight="balanced" moves every log-odds by about log(n0 / n1); undo it.
shift = np.log(n0 / n1)
oof["balanced, shifted back"] = expit(
    logit(np.clip(oof["balanced weights"], 1e-12, 1 - 1e-12)) - shift
)
print(
    f"\nany doctor visit: {len(yh)} person-years, {n1} with a visit ({yh.mean():.3f})"
)
print(f"out-of-fold predictions; shift = log({n0} / {n1}) = {shift:.3f}")
print("  model                   mean pred  log loss   Brier   ROC AUC")
for name, p in oof.items():
    print(
        f"  {name:22s}    {p.mean():.3f}    {log_loss(yh, p):.4f}   {brier_score_loss(yh, p):.4f}"
        f"   {roc_auc_score(yh, p):.4f}"
    )

curves = {
    name: calibration_curve(yh, oof[name], n_bins=10, strategy="quantile")
    for name in ["logistic", "balanced weights", "naive Bayes"]
}
print("\nreliability, 10 bins of 2,019 person-years: mean predicted -> observed")
print("  logistic          balanced weights   naive Bayes")
for i in range(10):
    print(
        "  "
        + "   ".join(f"{curves[m][1][i]:.3f} -> {curves[m][0][i]:.3f}" for m in curves)
    )
with open("reliability.csv", "w") as f:
    f.write("model,mean_predicted,observed\n")
    for name, (frac, mean) in curves.items():
        f.writelines(
            f"{name},{a:.4f},{b:.4f}\n" for a, b in zip(mean, frac, strict=True)
        )
