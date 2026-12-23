"""The worked example: 20 students, a revision session, pass or fail.

Attended:     8 passed, 2 failed
Not attended: 4 passed, 6 failed
"""

import numpy as np
import statsmodels.api as sm
from sklearn.linear_model import LogisticRegression

# One row per student: x = 1 if they attended, y = 1 if they passed.
x = np.array([1] * 10 + [0] * 10, dtype=float)
y = np.array([1] * 8 + [0] * 2 + [1] * 4 + [0] * 6, dtype=float)
X = np.column_stack([np.ones_like(x), x])  # intercept column first


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-z))


# Closed form: with one binary feature the fit reproduces the two group rates.
odds_attended, odds_not = 8 / 2, 4 / 6
w_exact = np.array([np.log(odds_not), np.log(odds_attended / odds_not)])
print(f"odds: attended {odds_attended:.3f}, not attended {odds_not:.3f}")
print(f"odds ratio {odds_attended / odds_not:.3f}")
print(
    f"exact fit: intercept = log(4/6) = {w_exact[0]:.4f}, slope = log(6) = {w_exact[1]:.4f}"
)

# Newton's method from w = 0, printing every step.
w = np.zeros(2)
print("\nNewton's method from w = 0")
for step in range(1, 6):
    p = sigmoid(X @ w)
    grad = X.T @ (y - p)  # gradient of the log-likelihood at the current w
    hess = X.T @ (X * (p * (1 - p))[:, None])  # X^T W X
    w = w + np.linalg.solve(hess, grad)
    ll = float(np.sum(y * np.log(sigmoid(X @ w)) + (1 - y) * np.log(sigmoid(-(X @ w)))))
    print(
        f"  step {step}: gradient before ({grad[0]:.2e}, {grad[1]:.2e}), "
        f"w = ({w[0]:.6f}, {w[1]:.6f}), log-likelihood {ll:.6f}"
    )

p = sigmoid(X @ w)
print(f"\nfitted P(pass): attended {p[0]:.4f}, not attended {p[-1]:.4f}")
print(f"sum of fitted probabilities {p.sum():.4f} = number of passes {y.sum():.0f}")

# Standard errors: inverse of X^T W X at the fit, and the classic 2x2 formula.
cov = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
se = np.sqrt(np.diag(cov))
se_table = np.sqrt(1 / 8 + 1 / 2 + 1 / 4 + 1 / 6)
lo, hi = np.exp(w[1] - 1.96 * se[1]), np.exp(w[1] + 1.96 * se[1])
print(f"standard error of the slope {se[1]:.4f} (2x2 formula: {se_table:.4f})")
print(f"95% interval for the odds ratio: {lo:.2f} to {hi:.2f}")

# The same fit with the libraries.
res = sm.Logit(y, X).fit(disp=0)
print(f"\nstatsmodels Logit: {res.params.round(4)}, standard errors {res.bse.round(4)}")
clf = LogisticRegression(alpha=0.0, tol=1e-10).fit(x[:, None], y)
print(
    f"scikit-learn LogisticRegression(alpha=0): intercept {clf.intercept_[0]:.4f}, "
    f"slope {clf.coef_[0, 0]:.4f}"
)
