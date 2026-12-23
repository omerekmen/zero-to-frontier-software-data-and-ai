"""Binary logistic regression from scratch: gradient descent and Newton's method (IRLS).

Data: the Wisconsin diagnostic breast-cancer set shipped with scikit-learn, 569 tumours.
Target: 1 if malignant. Features: three of the thirty, standardized.
"""

import numpy as np
import statsmodels.api as sm
from scipy import stats
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression

FEATURES = ["mean radius", "mean texture", "mean concave points"]


def sigmoid(z: np.ndarray) -> np.ndarray:
    # exp of a negative number only, so it never overflows
    e = np.exp(-np.abs(z))
    return np.where(z >= 0, 1.0 / (1.0 + e), e / (1.0 + e))


def log_likelihood(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    z = X @ w
    # log(sigmoid(z)) = -log(1 + e^-z), computed stably with logaddexp
    return float(-np.sum(y * np.logaddexp(0.0, -z) + (1 - y) * np.logaddexp(0.0, z)))


def fit_newton(
    X: np.ndarray, y: np.ndarray, tol: float = 1e-10, max_iter: int = 50
) -> tuple[np.ndarray, int]:
    """Newton's method = iteratively reweighted least squares (IRLS)."""
    w = np.zeros(X.shape[1])
    for it in range(1, max_iter + 1):
        p = sigmoid(X @ w)
        s = p * (1 - p)  # the weights of IRLS
        z = X @ w + (y - p) / s  # the working response
        w_new = np.linalg.solve(X.T @ (X * s[:, None]), X.T @ (s * z))
        if np.max(np.abs(w_new - w)) < tol:
            return w_new, it
        w = w_new
    raise RuntimeError("Newton's method did not converge (is the data separable?)")


def fit_gradient_descent(
    X: np.ndarray, y: np.ndarray, target: np.ndarray, tol: float = 1e-6
) -> tuple[np.ndarray, int]:
    """Plain gradient descent on the mean log-loss, run until it is within tol of target."""
    n = X.shape[0]
    lipschitz = np.linalg.eigvalsh(X.T @ X / n).max() / 4  # sigmoid' <= 1/4
    step = 1.0 / lipschitz
    w = np.zeros(X.shape[1])
    for it in range(1, 1_000_001):
        w -= step * X.T @ (sigmoid(X @ w) - y) / n
        if np.max(np.abs(w - target)) < tol:
            return w, it
    raise RuntimeError("gradient descent did not converge")


data = load_breast_cancer()
y = (data.target == 0).astype(float)  # scikit-learn codes malignant as 0
cols = [list(data.feature_names).index(f) for f in FEATURES]
raw = data.data[:, cols]
Z = (raw - raw.mean(axis=0)) / raw.std(axis=0)
X = np.column_stack([np.ones(len(y)), Z])
n, d = X.shape
print(
    f"{n} tumours, {int(y.sum())} malignant ({y.mean():.1%}); features: {', '.join(FEATURES)}"
)

w_newton, it_newton = fit_newton(X, y)
w_gd, it_gd = fit_gradient_descent(X, y, w_newton)
print(
    f"\nNewton (IRLS): {it_newton} iterations; gradient descent: {it_gd:,} iterations to 1e-6"
)

sm_res = sm.Logit(y, X).fit(disp=0, tol=1e-12)
sk = LogisticRegression(alpha=0.0, tol=1e-10, max_iter=10_000).fit(Z, y)
w_sk = np.concatenate([sk.intercept_, sk.coef_[0]])
print(
    f"max |ours - statsmodels Logit| = {np.max(np.abs(w_newton - sm_res.params)):.1e}"
)
print(f"max |ours - scikit-learn (alpha=0)| = {np.max(np.abs(w_newton - w_sk)):.1e}")

# Inference: standard errors from the inverse of the Fisher information X^T W X.
p = sigmoid(X @ w_newton)
cov = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
se = np.sqrt(np.diag(cov))
zval = w_newton / se
pval = 2 * stats.norm.sf(np.abs(zval))
print(
    f"max |our standard errors - statsmodels| = {np.max(np.abs(se - sm_res.bse)):.1e}"
)
print(
    "\n  term                   weight     s.e.       z    p-value  odds ratio (95% CI)"
)
for name, wj, sj, zj, pj in zip(
    ["intercept", *FEATURES], w_newton, se, zval, pval, strict=True
):
    if name == "intercept":
        print(f"  {name:20s} {wj:8.3f} {sj:8.3f} {zj:7.2f} {pj:10.1e}")
    else:
        lo, hi = np.exp(wj - 1.96 * sj), np.exp(wj + 1.96 * sj)
        print(
            f"  {name:20s} {wj:8.3f} {sj:8.3f} {zj:7.2f} {pj:10.1e}"
            f"  {np.exp(wj):6.2f} ({lo:.2f} to {hi:.2f})"
        )

ll = log_likelihood(X, y, w_newton)
ll0 = float(n * (y.mean() * np.log(y.mean()) + (1 - y.mean()) * np.log(1 - y.mean())))
print(f"\nlog-likelihood {ll:.2f}; intercept only {ll0:.2f}")
print(f"deviance {-2 * ll:.2f}; null deviance {-2 * ll0:.2f}; AIC {2 * d - 2 * ll:.2f}")
print(
    f"McFadden pseudo-R2 = 1 - (log-likelihood / intercept-only) = {1 - ll / ll0:.3f}"
)
print(f"sum of fitted probabilities {p.sum():.4f}; number malignant {y.sum():.0f}")

# What the weights mean, in probabilities.
p_avg = float(sigmoid(np.array([w_newton[0]]))[0])
p_cp = float(sigmoid(np.array([w_newton[0] + w_newton[3]]))[0])
print(f"\nP(malignant) for a tumour at the average of all three features: {p_avg:.3f}")
print(f"... with mean concave points one standard deviation higher: {p_cp:.3f}")
print(
    f"slope of the curve at p: w * p * (1 - p); at p = 0.5 that is w / 4 = {w_newton[3] / 4:.3f}"
)
