"""SVMs in a real workflow: scaling, choosing C and gamma inside cross-validation,
probabilities, several classes and unequal classes."""

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.datasets import (
    load_breast_cancer,
    load_digits,
    load_wine,
    make_classification,
)
from sklearn.metrics import brier_score_loss, log_loss, precision_score, recall_score
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
    validation_curve,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC

cv = StratifiedKFold(5, shuffle=True, random_state=0)

print("1. Scaling: 5-fold accuracy of an RBF SVM (C = 1, gamma = 'scale')")
for name, loader in (("wine", load_wine), ("breast cancer", load_breast_cancer)):
    x, y = loader(return_X_y=True)
    raw = cross_val_score(SVC(), x, y, cv=cv).mean()
    std = cross_val_score(make_pipeline(StandardScaler(), SVC()), x, y, cv=cv).mean()
    ratio = x.std(0).max() / x.std(0).min()
    print(
        f"   {name:13}  raw {raw:.4f}   standardized {std:.4f}   (largest/smallest feature sd {ratio:,.0f})"
    )

print("\n2. C and gamma by grid search inside cross-validation (breast cancer)")
x, y = load_breast_cancer(return_X_y=True)
pipe = make_pipeline(StandardScaler(), SVC())
grid = {"svc__C": 10.0 ** np.arange(-2, 4), "svc__gamma": 10.0 ** np.arange(-4, 2)}
search = GridSearchCV(pipe, grid, cv=cv).fit(x, y)
scores = search.cv_results_["mean_test_score"].reshape(6, 6)
print("   mean CV accuracy; rows C, columns gamma")
print("        C \\ gamma " + "".join(f"{g:>8g}" for g in grid["svc__gamma"]))
for c, row in zip(grid["svc__C"], scores, strict=True):
    print(f"   {c:14g} " + "".join(f"{s:8.4f}" for s in row))
best = search.best_params_
print(
    f"   best: C = {best['svc__C']:g}, gamma = {best['svc__gamma']:g}, CV accuracy {search.best_score_:.4f}"
)
outer = StratifiedKFold(5, shuffle=True, random_state=1)
nested = cross_val_score(GridSearchCV(pipe, grid, cv=cv), x, y, cv=outer)
print(
    f"   nested CV accuracy of the whole search: {nested.mean():.4f} (folds {np.round(nested, 4).tolist()})"
)

print("\n3. Validation curve over gamma (breast cancer, C = 10)")
gammas = 10.0 ** np.arange(-4, 1.01, 0.25)
train, test = validation_curve(
    make_pipeline(StandardScaler(), SVC(C=10.0)),
    x,
    y,
    param_name="svc__gamma",
    param_range=gammas,
    cv=cv,
)
n_sv = [
    make_pipeline(StandardScaler(), SVC(C=10.0, gamma=g)).fit(x, y)[-1].n_support_.sum()
    for g in gammas
]
rows = np.column_stack([gammas, train.mean(1), test.mean(1), n_sv])
print("      gamma   train acc   CV acc   support vectors (of 569)")
for r in rows[::2]:
    print(f"   {r[0]:8.4f}   {r[1]:9.4f}   {r[2]:6.4f}   {int(r[3]):6d}")
np.savetxt(
    "gamma_curve.csv",
    rows,
    delimiter=",",
    header="gamma,train_accuracy,cv_accuracy,support_vectors",
    comments="",
    fmt="%.6g",
)

print("\n4. Probabilities: calibrate the decision value (breast cancer, test 30%)")
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
svc = make_pipeline(StandardScaler(), SVC(C=10.0, gamma=0.01)).fit(x_tr, y_tr)
cal = CalibratedClassifierCV(
    make_pipeline(StandardScaler(), SVC(C=10.0, gamma=0.01)),
    method="sigmoid",
    cv=5,
    ensemble=False,
).fit(x_tr, y_tr)
proba = cal.predict_proba(x_te)[:, 1]
disagree = (svc.predict(x_te) != cal.predict(x_te)).sum()
f = svc.decision_function(x_te)
print(
    f"   decision values on the test set run from {f.min():.2f} to {f.max():.2f}: scores, not probabilities"
)
print(
    f"   sigmoid calibration: log loss {log_loss(y_te, proba):.4f}, Brier {brier_score_loss(y_te, proba):.4f}"
)
print(
    f"   test points where predict and the 0.5 threshold on the probability disagree: {disagree}"
)

print("\n5. Several classes (digits, 10 classes, test 30%)")
xd, yd = load_digits(return_X_y=True)
d_tr, d_te, yd_tr, yd_te = train_test_split(
    xd, yd, test_size=0.3, stratify=yd, random_state=0
)
ovo = make_pipeline(StandardScaler(), SVC()).fit(d_tr, yd_tr)
ovr = make_pipeline(
    StandardScaler(), LinearSVC(dual="auto", max_iter=10_000, random_state=0)
).fit(d_tr, yd_tr)
print(
    f"   SVC, RBF, one-vs-one: 45 binary problems, {ovo[-1].n_support_.sum()} support vectors in all,"
    f" test accuracy {ovo.score(d_te, yd_te):.4f}"
)
print(
    f"   LinearSVC, one-vs-rest: 10 binary problems, test accuracy {ovr.score(d_te, yd_te):.4f}"
)

print("\n6. Unequal classes: 5% positives, 4,000 points, test 50%")
xi, yi = make_classification(
    n_samples=4000,
    n_features=10,
    n_informative=4,
    weights=[0.95, 0.05],
    class_sep=0.8,
    random_state=0,
)
i_tr, i_te, yi_tr, yi_te = train_test_split(
    xi, yi, test_size=0.5, stratify=yi, random_state=0
)
for cw in (None, "balanced"):
    m = make_pipeline(StandardScaler(), SVC(class_weight=cw)).fit(i_tr, yi_tr)
    pred = m.predict(i_te)
    print(
        f"   class_weight={cw!s:9}  recall of the rare class {recall_score(yi_te, pred):.3f},"
        f" precision {precision_score(yi_te, pred):.3f}, accuracy {(pred == yi_te).mean():.4f}"
    )
