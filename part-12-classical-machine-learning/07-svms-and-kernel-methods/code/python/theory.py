"""The theory section's claims, tested: the kernel trick and the representer theorem,
the leave-one-out bound #SV / n, a margin bound from Rademacher complexity, and an RBF SVM
whose error approaches the Bayes error as the sample grows."""

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import (
    GridSearchCV,
    LeaveOneOut,
    StratifiedKFold,
    cross_val_score,
)
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC

Array = NDArray[np.float64]
rng = np.random.default_rng(0)

print("1. The kernel trick and the representer theorem")
x2 = rng.normal(size=(200, 2))
y2 = np.where(
    x2[:, 0] ** 2 + 0.5 * x2[:, 1] ** 2 + 0.3 * x2[:, 0] * x2[:, 1] > 1.2, 1, -1
)
r2 = np.sqrt(2.0)
phi = np.column_stack(
    [
        np.ones(200),
        r2 * x2[:, 0],
        r2 * x2[:, 1],
        x2[:, 0] ** 2,
        x2[:, 1] ** 2,
        r2 * x2[:, 0] * x2[:, 1],
    ]
)
kern = SVC(kernel="poly", degree=2, gamma=1.0, coef0=1.0, C=10.0, tol=1e-8).fit(x2, y2)
expl = SVC(kernel="linear", C=10.0, tol=1e-8).fit(phi, y2)
w_span = (
    kern.dual_coef_[0] @ phi[kern.support_]
)  # sum over support vectors of alpha_i y_i phi(x_i)
print(
    "   kernel (x.z + 1)^2 against a linear SVM on the 6 explicit features of the same kernel:"
)
print(
    f"   max |w_explicit - sum alpha_i y_i phi(x_i)| = {np.abs(expl.coef_[0] - w_span).max():.1e};"
)
print(
    f"   intercepts {kern.intercept_[0]:.6f} and {expl.intercept_[0]:.6f};"
    f" {len(kern.support_)} support vectors of 200 points"
)

print("\n2. Leave-one-out error is at most (number of support vectors) / n")
x, y = load_breast_cancer(return_X_y=True)
s = StandardScaler().fit_transform(x)  # scaling outside the loop is fine for this check
print("        C   gamma   support vectors   #SV / n   LOO error   10-fold error")
for C, gamma in ((1.0, 0.01), (10.0, 0.01), (100.0, 0.001), (10.0, 0.3)):
    svc = SVC(C=C, gamma=gamma)
    n_sv = svc.fit(s, y).n_support_.sum()
    loo = 1 - cross_val_score(svc, s, y, cv=LeaveOneOut()).mean()
    kf = (
        1
        - cross_val_score(
            svc, s, y, cv=StratifiedKFold(10, shuffle=True, random_state=0)
        ).mean()
    )
    print(
        f"   {C:6g}  {gamma:6g}   {n_sv:15d}   {n_sv / len(y):7.4f}   {loo:9.4f}   {kf:13.4f}"
    )
svc = SVC(C=10.0, gamma=0.01).fit(s, y)
f_all = svc.decision_function(s)
outside = np.flatnonzero(~np.isin(np.arange(len(y)), svc.support_))[:5]
diffs = []
for i in outside:
    keep = np.arange(len(y)) != i
    diffs.append(
        np.abs(
            SVC(C=10.0, gamma=0.01).fit(s[keep], y[keep]).decision_function(s) - f_all
        ).max()
    )
print(
    f"   refitting without each of 5 non-support vectors changes f by at most {max(diffs):.1e}"
)

print("\n3. A margin bound: with probability 0.95, for every f with |f|_H <= B,")
print(
    "   P(error) <= (share of training margins < 1) + 2 B sqrt(sum k(x_i, x_i)) / n + 3 sqrt(log(2/0.05) / 2n)"
)
n = len(y)
ys = np.where(y == 1, 1.0, -1.0)
print(
    "        C   |f|_H = B   margins < 1   complexity term   confidence term   bound   test error (10-fold)"
)
for C in (0.1, 1.0, 10.0, 100.0):
    svc = SVC(C=C, gamma=0.01).fit(s, y)
    sv = s[svc.support_]
    K = np.exp(-0.01 * ((sv[:, None, :] - sv[None, :, :]) ** 2).sum(-1))
    B = np.sqrt(svc.dual_coef_[0] @ K @ svc.dual_coef_[0])
    margin_err = (ys * svc.decision_function(s) < 1).mean()
    comp = 2 * B * np.sqrt(n * 1.0) / n  # k(x, x) = 1 for the RBF kernel
    conf = 3 * np.sqrt(np.log(2 / 0.05) / (2 * n))
    kf = (
        1
        - cross_val_score(
            SVC(C=C, gamma=0.01),
            s,
            y,
            cv=StratifiedKFold(10, shuffle=True, random_state=0),
        ).mean()
    )
    print(
        f"   {C:6g}   {B:9.2f}   {margin_err:11.4f}   {comp:15.4f}   {conf:15.4f}"
        f"   {margin_err + comp + conf:5.3f}   {kf:.4f}"
    )
print(
    "   (B is chosen after seeing the data; a union bound over a grid of B adds a little more)"
)

print("\n4. Capacity: random labels on breast cancer")
y_rand = rng.permutation(y)
for name, model in (
    ("RBF, C = 1e4, gamma = 1", SVC(C=1e4, gamma=1.0)),
    ("linear, C = 1e4", LinearSVC(C=1e4, max_iter=100_000, random_state=0)),
):
    model.fit(s, y_rand)
    kf = cross_val_score(
        model, s, y_rand, cv=StratifiedKFold(5, shuffle=True, random_state=0)
    ).mean()
    print(
        f"   {name:24} training accuracy {model.score(s, y_rand):.4f}, 5-fold accuracy {kf:.4f}"
    )

print(
    "\n5. Learning curve against the Bayes error: N(0, I) against N(0, 9I) in 2-D, equal priors"
)
r2_bayes = 2 * np.log(9.0) / (1 - 1 / 9)  # the Bayes rule: class 0 inside |x|^2 < r^2
bayes = 0.5 * (np.exp(-r2_bayes / 2) + 1 - np.exp(-r2_bayes / 18))
print(f"   Bayes rule |x|^2 < {r2_bayes:.4f}, Bayes error {bayes:.4f}")


def sample(m: int) -> tuple[Array, NDArray[np.int64]]:
    lab = rng.integers(0, 2, m)
    return rng.normal(size=(m, 2)) * np.where(lab == 1, 3.0, 1.0)[:, None], lab


x_test, y_test = sample(20_000)
grid = {"C": [1.0, 10.0, 100.0], "gamma": [0.1, 0.5, 2.0]}
rows = []
print(
    "        n   RBF SVM (C, gamma by 5-fold CV)   linear SVM   mean over 5 training sets"
)
for m in (50, 100, 200, 400, 800, 1600, 3200):
    e_rbf, e_lin = [], []
    for _ in range(5):
        xt, yt = sample(m)
        search = GridSearchCV(
            SVC(), grid, cv=StratifiedKFold(5, shuffle=True, random_state=0)
        ).fit(xt, yt)
        e_rbf.append(1 - search.score(x_test, y_test))
        lin = LinearSVC(C=1.0, random_state=0).fit(xt, yt)
        e_lin.append(1 - lin.score(x_test, y_test))
    rows.append((m, np.mean(e_rbf), np.mean(e_lin), bayes))
    print(f"   {m:6d}   {np.mean(e_rbf):31.4f}   {np.mean(e_lin):10.4f}")
np.savetxt(
    "learning_curve.csv",
    np.array(rows),
    delimiter=",",
    header="n,rbf_svm,linear_svm,bayes",
    comments="",
    fmt="%.6g",
)
