"""When the classes can be separated, the maximum-likelihood weights do not exist.

Part 1: all 30 breast-cancer features are linearly separable; what the libraries do.
Part 2: on a small separable set, gradient descent drives the weights to infinity while
their direction turns toward the maximum-margin hyperplane. Writes separation.csv.
"""

import warnings

import numpy as np
import statsmodels.api as sm
from scipy.optimize import LinearConstraint, linprog, minimize
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression

data = load_breast_cancer()
y01 = (data.target == 0).astype(float)
s = 2 * y01 - 1  # labels as -1 / +1
Z = (data.data - data.data.mean(axis=0)) / data.data.std(axis=0)
X = np.column_stack([np.ones(len(s)), Z])

# Is there a w with s_i x_i.w >= 1 for every tumour? A linear program answers exactly.
lp = linprog(
    np.zeros(X.shape[1]),
    A_ub=-(s[:, None] * X),
    b_ub=-np.ones(len(s)),
    bounds=(None, None),
)
print(f"30 features: a separating hyperplane exists: {lp.status == 0}")

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    try:
        sm.Logit(y01, X).fit(disp=0, maxiter=100)
        sm_msg = (
            ", ".join(sorted({type(w.message).__name__ for w in caught}))
            or "no warning"
        )
    except np.linalg.LinAlgError as err:
        sm_msg = f"{type(err).__name__}: {err}"
print(f"statsmodels Logit: {sm_msg}")
for alpha in (0.0, 1.0):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        m = LogisticRegression(alpha=alpha, max_iter=10_000).fit(Z, y01)
    p = np.clip(m.predict_proba(Z)[:, 1], 1e-300, 1 - 1e-16)
    loss = -np.mean(y01 * np.log(p) + (1 - y01) * np.log(1 - p))
    print(
        f"scikit-learn alpha={alpha}: {int(m.n_iter_[0])} iterations, {len(caught)} warnings, "
        f"largest |weight| {np.max(np.abs(m.coef_)):,.1f}, training log loss {loss:.2e}"
    )

# Part 2: 40 points in the plane, two well-separated clouds; intercept as a weight.
rng = np.random.default_rng(3)
A = rng.normal([1.5, 1.0], 0.6, size=(20, 2))
B = rng.normal([-1.0, -1.5], 0.6, size=(20, 2))
P = np.column_stack([np.ones(40), np.vstack([A, B])])
t = np.array([1.0] * 20 + [-1.0] * 20)

# The maximum-margin direction: minimize ||w||^2 / 2 subject to t_i p_i.w >= 1.


def half_sq_norm(w: np.ndarray) -> float:
    return 0.5 * float(w @ w)


def half_sq_norm_grad(w: np.ndarray) -> np.ndarray:
    return w


svm = minimize(
    half_sq_norm,
    np.zeros(3),
    jac=half_sq_norm_grad,
    constraints=[LinearConstraint(t[:, None] * P, lb=1.0, ub=np.inf)],
    method="SLSQP",
    options={"ftol": 1e-14, "maxiter": 1000},
)
u = svm.x / np.linalg.norm(svm.x)
print(
    f"\n40 separable points: max-margin solved {svm.success}, margin {1 / np.linalg.norm(svm.x):.4f}"
)

step = 1.0 / (np.linalg.eigvalsh(P.T @ P / 40).max() / 4)
w = np.zeros(3)
marks = sorted({round(10 ** (k / 4)) for k in range(25)})
rows = []
print("  iteration      ||w||   training loss   angle to max-margin (degrees)")
for it in range(1, marks[-1] + 1):
    margins = t * (P @ w)
    w += (
        step * (P.T @ (t / (1 + np.exp(margins)))) / 40
    )  # minus the gradient of the mean loss
    if it in marks:
        loss = float(np.mean(np.logaddexp(0.0, -t * (P @ w))))
        angle = float(np.degrees(np.arccos(np.clip(w @ u / np.linalg.norm(w), -1, 1))))
        rows.append((it, float(np.linalg.norm(w)), loss, angle))
        if it in {1, 10, 100, 1000, 10_000, 100_000, 1_000_000}:
            print(
                f"  {it:9,d}  {np.linalg.norm(w):9.3f}   {loss:12.3e}    {angle:8.3f}"
            )
with open("separation.csv", "w") as f:
    f.write("iteration,norm_w,train_loss,angle_deg\n")
    f.writelines(f"{row[0]},{row[1]:.5f},{row[2]:.6e},{row[3]:.5f}\n" for row in rows)
