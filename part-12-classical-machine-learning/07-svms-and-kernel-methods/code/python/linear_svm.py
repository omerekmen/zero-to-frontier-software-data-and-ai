"""Linear SVMs: dual coordinate descent (Hsieh et al., 2008), the method inside liblinear
and scikit-learn's LinearSVC, written from scratch for the hinge and squared hinge losses;
then the hinge loss beside the logistic loss."""

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

Array = NDArray[np.float64]


def dcd(
    x: Array,
    y: Array,
    C: float,
    loss: str,
    tol: float = 1e-6,
    max_epochs: int = 100_000,
) -> tuple[Array, int]:
    """Minimize 1/2 |w|^2 + C sum loss(y_i w.x_i) through its dual, one coordinate at a time.
    A column of ones is appended to x, so the last weight is the intercept and is
    penalized, as in liblinear."""
    xa = np.hstack([x, np.ones((len(x), 1))])
    n = len(y)
    upper, diag = (C, 0.0) if loss == "hinge" else (np.inf, 0.5 / C)
    qd = (xa**2).sum(1) + diag
    a, w = np.zeros(n), np.zeros(xa.shape[1])
    rng = np.random.default_rng(0)
    for epoch in range(1, max_epochs + 1):
        pg_max, pg_min = -np.inf, np.inf
        for i in rng.permutation(n):
            g = y[i] * (w @ xa[i]) - 1.0 + diag * a[i]  # derivative of the dual in a_i
            pg = min(g, 0.0) if a[i] == 0 else max(g, 0.0) if a[i] == upper else g
            pg_max, pg_min = max(pg_max, pg), min(pg_min, pg)
            if pg != 0.0:
                new = min(max(a[i] - g / qd[i], 0.0), upper)
                w += (new - a[i]) * y[i] * xa[i]
                a[i] = new
        if pg_max - pg_min < tol:
            return w, epoch
    return w, max_epochs


def primal(w: Array, x: Array, y: Array, C: float, loss: str) -> float:
    m = np.maximum(0.0, 1.0 - y * (x @ w[:-1] + w[-1]))
    return 0.5 * w @ w + C * (m.sum() if loss == "hinge" else (m**2).sum())


x, y = load_breast_cancer(return_X_y=True)
y = np.where(y == 1, 1.0, -1.0)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
sc = StandardScaler().fit(x_tr)
s_tr, s_te = sc.transform(x_tr), sc.transform(x_te)

print(
    "1. Dual coordinate descent against LinearSVC (breast cancer, standardized, C = 1)"
)
print(
    "   loss            epochs   primal objective   LinearSVC objective   max |w diff|   test acc"
)
for loss in ("hinge", "squared_hinge"):
    w, epochs = dcd(s_tr, y_tr, 1.0, loss)
    sk = LinearSVC(
        loss=loss, C=1.0, dual=True, tol=1e-6, max_iter=1_000_000, random_state=0
    ).fit(s_tr, y_tr)
    w_sk = np.append(sk.coef_[0], sk.intercept_[0])
    acc = (np.sign(s_te @ w[:-1] + w[-1]) == y_te).mean()
    print(
        f"   {loss:14} {epochs:7d}   {primal(w, s_tr, y_tr, 1.0, loss):16.6f}"
        f"   {primal(w_sk, s_tr, y_tr, 1.0, loss):19.6f}   {np.abs(w - w_sk).max():12.1e}   {acc:8.4f}"
    )

print("\n2. Which training points carry weight (C = 1)")
w, _ = dcd(s_tr, y_tr, 1.0, "hinge")
margin = y_tr * (s_tr @ w[:-1] + w[-1])
lr = LogisticRegression(alpha=1.0, tol=1e-10, max_iter=10_000).fit(s_tr, y_tr)
p = 1.0 / (
    1.0 + np.exp(y_tr * lr.decision_function(s_tr))
)  # weight of each point in the gradient
print(f"   hinge SVM: {(margin < 1 - 1e-6).sum()} points inside or beyond the margin,")
print(
    f"     {(np.abs(margin - 1) <= 1e-6).sum()} on it, {(margin > 1 + 1e-6).sum()} outside it with no influence"
)
print(
    f"   logistic regression: every point has weight; smallest {p.min():.1e}, median {np.median(p):.1e}"
)
print(
    f"   test accuracy: hinge SVM {(np.sign(s_te @ w[:-1] + w[-1]) == y_te).mean():.4f},"
    f" logistic {lr.score(s_te, y_te):.4f}"
)

print("\n3. Losses as functions of the margin z = y f(x)")
print("       z     0-1    hinge   squared hinge   logistic (log2)")
z = np.round(np.arange(-2.0, 3.0001, 0.05), 2)
losses = np.column_stack(
    [
        z,
        (z <= 0).astype(float),
        np.maximum(0, 1 - z),
        np.maximum(0, 1 - z) ** 2,
        np.log2(1 + np.exp(-z)),
    ]
)
for row in losses[::20]:
    print(
        f"   {row[0]:5.1f}  {row[1]:6.3f}  {row[2]:6.3f}  {row[3]:14.3f}  {row[4]:16.3f}"
    )
np.savetxt(
    "losses.csv",
    losses,
    delimiter=",",
    header="margin,zero_one,hinge,squared_hinge,logistic",
    comments="",
    fmt="%.6g",
)
