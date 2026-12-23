"""Ridge and lasso by hand on the five students of chapter 12.1, checked against scikit-learn.

The chapter's objective (glmnet and scikit-learn's ElasticNet use the same scaling):

    J(b, w) = 1/(2n) * ||y - b - Xw||^2 + lam * (alpha * ||w||_1 + (1 - alpha)/2 * ||w||^2)

alpha = 0 is ridge, alpha = 1 is lasso. scikit-learn's Ridge drops the 1/(2n), so its
`alpha` equals n * lam.
"""

import numpy as np
from sklearn.linear_model import Lasso, Ridge

x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])  # hours studied
y = np.array([2.0, 4.0, 5.0, 4.0, 5.0])  # test score
n = len(x)
xc, yc = x - x.mean(), y - y.mean()  # the intercept is never penalized: center first
sxx, sxy = float(xc @ xc), float(xc @ yc)
print(
    f"n = {n}, mean x = {x.mean():.1f}, mean y = {y.mean():.1f}, Sxx = {sxx:.1f}, Sxy = {sxy:.1f}"
)
print(f"least squares: slope = {sxy / sxx:.4f}")


def ridge_slope(lam: float) -> float:
    return sxy / (sxx + n * lam)


def soft_threshold(z: float, t: float) -> float:
    """sign(z) * max(|z| - t, 0), with an exact 0.0 (never -0.0) inside [-t, t]."""
    if z > t:
        return z - t
    if z < -t:
        return z + t
    return 0.0


def lasso_slope(lam: float) -> float:
    return soft_threshold(sxy / n, lam) / (sxx / n)


print("\n  lambda   ridge slope  intercept   lasso slope  intercept")
for lam in [0.0, 0.4, 1.0, 1.2, 2.0, 10.0]:
    r, l = ridge_slope(lam), lasso_slope(lam)
    print(
        f"  {lam:6.1f}   {r:11.4f}  {y.mean() - r * x.mean():9.4f}   "
        f"{l:11.4f}  {y.mean() - l * x.mean():9.4f}"
    )

lam_max = abs(sxy) / n
print(f"\nlasso slope is exactly 0 for lambda >= |Sxy|/n = {lam_max:.1f}")

# scikit-learn agrees once the penalty scales match.
X = x.reshape(-1, 1)
for lam in [0.4, 2.0]:
    sk_ridge = Ridge(alpha=n * lam).fit(X, y)
    sk_lasso = Lasso(alpha=lam).fit(X, y)
    print(
        f"scikit-learn, lambda = {lam}: Ridge(alpha={n * lam:g}) slope = {sk_ridge.coef_[0]:.4f}, "
        f"Lasso(alpha={lam:g}) slope = {sk_lasso.coef_[0]:.4f}"
    )

# Effective degrees of freedom of the ridge fit: 1 for the intercept plus Sxx / (Sxx + n*lam).
for lam in [0.0, 2.0, 10.0]:
    print(
        f"ridge degrees of freedom at lambda = {lam:4.1f}: {1 + sxx / (sxx + n * lam):.3f}"
    )

# Leave-one-out error: does shrinking help predict the student we left out?
print("\nleave-one-out mean squared error")
for lam in [0.0, 0.4, 1.0, 2.0, 5.0]:
    errs = []
    for i in range(n):
        keep = np.arange(n) != i
        xi, yi = x[keep], y[keep]
        xm, ym = xi.mean(), yi.mean()
        s = ((xi - xm) @ (yi - ym)) / ((xi - xm) @ (xi - xm) + (n - 1) * lam)
        errs.append((y[i] - (ym + s * (x[i] - xm))) ** 2)
    print(f"  ridge, lambda = {lam:3.1f}: {np.mean(errs):.4f}")
