"""Ridge, lasso and elastic net from scratch on the diabetes data, checked against scikit-learn.

Objective (glmnet scaling, also scikit-learn's Lasso and ElasticNet):
    1/(2n) ||y - Xw||^2 + lam * (alpha ||w||_1 + (1 - alpha)/2 ||w||^2)
Features are standardized and y is centered, so the intercept is the mean of y and is never penalized.
Writes ridge_path.csv, lasso_path.csv and lasso_cv.csv for the chapter's charts.
"""

import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.linear_model import (
    BayesianRidge,
    ElasticNet,
    Lasso,
    LassoCV,
    Ridge,
    RidgeCV,
)
from sklearn.model_selection import KFold

data = load_diabetes(scaled=False)
names = ["age", "sex", "bmi", "bp", "s1", "s2", "s3", "s4", "s5", "s6"]
X_raw, y_raw = data.data, data.target
n, p = X_raw.shape
mu, sd = X_raw.mean(axis=0), X_raw.std(axis=0)  # population std, as StandardScaler
X = (X_raw - mu) / sd
y = y_raw - y_raw.mean()
print(
    f"diabetes: n = {n}, p = {p}, y mean = {y_raw.mean():.2f}, y std = {y_raw.std():.2f}"
)


def ridge_svd(X: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """w = V diag(d / (d^2 + n lam)) U^T y: each singular direction is shrunk by d^2 / (d^2 + n lam)."""
    U, d, Vt = np.linalg.svd(X, full_matrices=False)
    return Vt.T @ ((d / (d**2 + X.shape[0] * lam)) * (U.T @ y))


def soft_threshold(z: float, t: float) -> float:
    """sign(z) * max(|z| - t, 0), with an exact 0.0 (never -0.0) inside [-t, t]."""
    if z > t:
        return z - t
    if z < -t:
        return z + t
    return 0.0


def enet_cd(
    X: np.ndarray,
    y: np.ndarray,
    lam: float,
    alpha: float = 1.0,
    w0=None,
    tol: float = 1e-12,
    max_sweeps: int = 100_000,
) -> tuple[np.ndarray, int]:
    """Cyclic coordinate descent on the elastic-net objective; alpha = 1 is the lasso.

    Keeps the residual r = y - Xw up to date, so one coordinate update costs O(n)."""
    n, p = X.shape
    w = np.zeros(p) if w0 is None else w0.copy()
    r = y - X @ w
    col_sq = (X**2).sum(axis=0) / n  # = 1 for standardized columns
    for sweep in range(1, max_sweeps + 1):
        max_change = 0.0
        for j in range(p):
            old = w[j]
            # correlation of column j with the partial residual
            rho = X[:, j] @ r / n + col_sq[j] * old
            new = soft_threshold(rho, lam * alpha) / (col_sq[j] + lam * (1 - alpha))
            if new != old:
                r -= X[:, j] * (new - old)
                w[j] = new
                max_change = max(max_change, abs(new - old))
        if max_change < tol:
            return w, sweep
    return w, max_sweeps


# 1. From scratch against scikit-learn at one penalty each.
lam = 1.0
w_ridge = ridge_svd(X, y, lam)
w_sk = Ridge(alpha=n * lam, fit_intercept=False).fit(X, y).coef_
print(
    f"\nridge, lam = {lam}: max |scratch - sklearn Ridge(alpha={n * lam:g})| = {np.abs(w_ridge - w_sk).max():.1e}"
)
w_lasso, sweeps = enet_cd(X, y, lam)
w_sk = (
    Lasso(alpha=lam, fit_intercept=False, tol=1e-12, max_iter=1_000_000).fit(X, y).coef_
)
print(
    f"lasso, lam = {lam}: max |scratch - sklearn Lasso| = {np.abs(w_lasso - w_sk).max():.1e} "
    f"({sweeps} sweeps), nonzero: {', '.join(n_ for n_, w in zip(names, w_lasso) if w != 0)}"
)
w_enet, sweeps = enet_cd(X, y, lam, alpha=0.5)
w_sk = (
    ElasticNet(
        alpha=lam, l1_ratio=0.5, fit_intercept=False, tol=1e-12, max_iter=1_000_000
    )
    .fit(X, y)
    .coef_
)
print(
    f"elastic net, lam = {lam}, alpha = 0.5: max |scratch - sklearn| = {np.abs(w_enet - w_sk).max():.1e} "
    f"({sweeps} sweeps), {np.count_nonzero(w_enet)} nonzero"
)
w_ols = np.linalg.lstsq(X, y, rcond=None)[0]
print("\n  feature      OLS    ridge    lasso  elastic net")
for j, nm in enumerate(names):
    print(
        f"  {nm:6s} {w_ols[j]:8.2f} {w_ridge[j]:8.2f} {w_lasso[j]:8.2f} {w_enet[j]:8.2f}"
    )
print(
    f"  {'norm':6s} {np.linalg.norm(w_ols):8.2f} {np.linalg.norm(w_ridge):8.2f} "
    f"{np.linalg.norm(w_lasso):8.2f} {np.linalg.norm(w_enet):8.2f}"
)
corr = np.corrcoef(X, rowvar=False)
a, b = (
    int(v) for v in np.unravel_index(np.argmax(np.abs(np.triu(corr, 1))), corr.shape)
)
print(f"most correlated pair: {names[a]} and {names[b]}, r = {corr[a, b]:.2f}")
d = np.linalg.svd(X, compute_uv=False)
print(
    f"singular values of X: {d.max():.1f} down to {d.min():.2f} (condition number {d.max() / d.min():.0f})"
)
print(
    f"ridge effective degrees of freedom at lam = {lam}: {np.sum(d**2 / (d**2 + n * lam)):.2f} of {p}"
)

# 2. The lasso path, with warm starts, from lam_max (all zero) down to lam_max / 1000.
lam_max = np.abs(X.T @ y).max() / n
lams = lam_max * np.logspace(0, -3, 100)
path_list, w, total_sweeps = [], np.zeros(p), 0
entered: dict[str, float] = {}
for lam_k in lams:
    w, s = enet_cd(X, y, lam_k, w0=w)
    total_sweeps += s
    path_list.append(w.copy())
    for j in np.flatnonzero(w).tolist():
        entered.setdefault(names[j], lam_k)
path = np.array(path_list)
print(
    f"\nlasso path: lam_max = {lam_max:.3f}, 100 values down to {lams[-1]:.4f}, {total_sweeps} sweeps in all"
)
print("order of entry: " + ", ".join(f"{k} ({v:.2f})" for k, v in entered.items()))
print(f"at the end of the path: max |w - OLS| = {np.abs(path[-1] - w_ols).max():.2f}")
np.savetxt(
    "lasso_path.csv",
    np.column_stack([np.log10(lams), path]),
    delimiter=",",
    header="log10_lambda," + ",".join(names),
    comments="",
    fmt="%.6g",
)
r_lams = np.logspace(2, -3, 60)
r_path = np.array([ridge_svd(X, y, l) for l in r_lams])
np.savetxt(
    "ridge_path.csv",
    np.column_stack([np.log10(r_lams), r_path]),
    delimiter=",",
    header="log10_lambda," + ",".join(names),
    comments="",
    fmt="%.6g",
)
print(
    f"ridge path: lam from 100 to 0.001; at lam = 100 the largest |w| is {np.abs(r_path[0]).max():.2f}, "
    f"and no coefficient is exactly 0 anywhere on the path: {bool(np.all(r_path != 0))}"
)

# 3. Ten-fold cross-validation over the same grid, with the one-standard-error rule.
folds = list(KFold(10, shuffle=True, random_state=0).split(X))
mse = np.zeros((len(folds), len(lams)))
for f, (tr, te) in enumerate(folds):
    # Standardize inside the fold, with the training part's statistics only.
    m, s = X_raw[tr].mean(axis=0), X_raw[tr].std(axis=0)
    Xtr, Xte = (X_raw[tr] - m) / s, (X_raw[te] - m) / s
    ytr_mean = y_raw[tr].mean()
    ytr = y_raw[tr] - ytr_mean
    lmax_f = np.abs(Xtr.T @ ytr).max() / len(tr)
    w = np.zeros(p)
    for k, lam_k in enumerate(lams):
        w, _ = enet_cd(Xtr, ytr, lam_k, w0=w) if lam_k < lmax_f else (np.zeros(p), 0)
        mse[f, k] = np.mean((y_raw[te] - ytr_mean - Xte @ w) ** 2)
cv_mean, cv_se = mse.mean(axis=0), mse.std(axis=0, ddof=1) / np.sqrt(len(folds))
k_min = int(np.argmin(cv_mean))
# the largest lam whose CV error is within one standard error of the minimum
k_1se = int(np.flatnonzero(cv_mean <= cv_mean[k_min] + cv_se[k_min])[0])
nnz = (path != 0).sum(axis=1)
baseline = np.mean([np.mean((y_raw[te] - y_raw[tr].mean()) ** 2) for tr, te in folds])
print(f"\n10-fold CV: predicting the mean gives MSE {baseline:.0f}")
print(
    f"  lam_min = {lams[k_min]:.3f}: CV MSE {cv_mean[k_min]:.0f} +- {cv_se[k_min]:.0f}, {nnz[k_min]} features"
)
print(
    f"  lam_1se = {lams[k_1se]:.3f}: CV MSE {cv_mean[k_1se]:.0f}, {nnz[k_1se]} features: "
    + ", ".join(nm for nm, w in zip(names, path[k_1se]) if w != 0)
)
print(f"  smallest lam ({lams[-1]:.4f}, close to OLS): CV MSE {cv_mean[-1]:.0f}")
np.savetxt(
    "lasso_cv.csv",
    np.column_stack([np.log10(lams), cv_mean, cv_mean - cv_se, cv_mean + cv_se, nnz]),
    delimiter=",",
    header="log10_lambda,cv_mse,low,high,nonzero",
    comments="",
    fmt="%.6g",
)
sk = LassoCV(alphas=lams, cv=folds, tol=1e-10, max_iter=1_000_000).fit(X, y_raw)
print(
    f"  LassoCV on the same folds picks lam = {sk.alpha_:.3f} "
    f"(it standardizes once on all the data, so its curve differs slightly)"
)

# 4. The Bayesian view: ridge is the posterior mean under a Gaussian prior on w.
br = BayesianRidge(fit_intercept=False).fit(X, y)
# prior precision / noise precision = the ridge penalty in scikit-learn's sum form
ratio = br.lambda_ / br.alpha_
w_map = Ridge(alpha=ratio, fit_intercept=False).fit(X, y).coef_
print(
    f"\nBayesianRidge (evidence maximization): noise std {1 / np.sqrt(br.alpha_):.1f}, "
    f"prior std {1 / np.sqrt(br.lambda_):.1f}"
)
print(
    f"  equivalent ridge penalty sigma^2/tau^2 = {ratio:.2f} (lam = {ratio / n:.4f}); "
    f"max |posterior mean - Ridge(alpha={ratio:.2f})| = {np.abs(br.coef_ - w_map).max():.1e}"
)
rcv = RidgeCV(alphas=np.logspace(-3, 3, 61), fit_intercept=False).fit(X, y)
print(
    f"  RidgeCV (efficient leave-one-out) picks alpha = {rcv.alpha_:.2f} (lam = {rcv.alpha_ / n:.4f})"
)
