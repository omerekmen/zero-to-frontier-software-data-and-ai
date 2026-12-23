# 12.2 Regularization

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.1 Linear regression](../01-linear-regression/README.md) · [12.3 Logistic regression and GLMs →](../03-logistic-regression-and-glms/README.md) · [Code](code/)

Regularization adds a penalty on the size of the weights to the least-squares objective. It accepts a little bias in exchange for a large drop in variance, so the model predicts better on new data. Ridge, lasso and elastic net differ only in the penalty, and each one is the most probable model under a different prior belief about the weights.

## Level map

Read up to your level and stop there. The L1 layer assumes only the big idea of chapter [12.1](../01-linear-regression/README.md); each deeper layer adds the prerequisites listed below.

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea | Explain why a model that fits its training data less closely can predict new data better |
| L2 | + Formal setup, worked example, Python | Fit ridge, lasso and elastic net, convert penalties between libraries, and choose the penalty by cross-validation |
| L3 | + Derivations, in practice, Rust | Derive each solution three ways, implement coordinate descent, and build a tuning pipeline that leaks nothing |
| L4 | + Theory and proofs, at scale and in production | Quantify ridge's bias and variance, state when the lasso finds the right features, and fit whole paths on millions of rows |
| L5 | + Architecture and trade-offs | Choose between ridge, lasso, elastic net and their alternatives for a real system, and defend the choice |
| L6 | + Frontier | Connect explicit penalties to implicit regularization, interpolation and inference after selection |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.1 Linear regression](../01-linear-regression/README.md) | Everything; its five students return in the worked example | L1 |
| [0.5 The ML recipe](../../part-00-orientation/05-the-ml-recipe.md) (bias and variance) | The big idea, theory and proofs | L1 |
| [1.2 Vectors and matrices](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) (norms) | Formal setup, Python | L2 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) (SVD, eigenvalues) | Derivations, theory and proofs | L3 |
| [1.9 Optimization](../../part-01-mathematical-foundations/09-optimization.md) (convexity, KKT conditions, proximal methods) | Derivations, Rust | L3 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) and [1.8 Statistics](../../part-01-mathematical-foundations/08-statistics-and-inference.md) (priors, MAP) | The Bayesian view | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [1.11 High-dimensional geometry](../../part-01-mathematical-foundations/11-high-dimensional-geometry.md) | Theory and proofs, frontier | L4 |

## [L1] The big idea

Regularization is a deliberate handicap. Plain least squares (chapter [12.1](../01-linear-regression/README.md)) chooses the weights that fit the training data as closely as possible, so it also fits that sample's accidents. Regularization adds a second goal: keep the weights small. The fit gets slightly worse on the data you have and usually better on data you have not seen.

**Why fitting worse can predict better.** A dataset is one sample of a noisy world. Draw a different sample and least squares gives different weights, sometimes wildly different when examples are few or features overlap. That jumpiness is called *variance*. Pulling the weights toward zero makes them steadier from sample to sample, at the cost of a small, systematic pull away from the truth, called *bias*. When variance is the bigger problem, the trade pays off.

**An analogy.** In chapter [12.1](../01-linear-regression/README.md) a rigid rod was tied to every data point by a spring, and it settled where the springs' total energy was lowest. Regularization adds one more spring, which pulls the rod toward flat. The stiffer that extra spring, the flatter the rod and the less any single point can tilt it. The stiffness is the *penalty strength*, written λ (lambda).

**Three ways to keep weights small.**

- **Ridge** penalizes the sum of squared weights. It shrinks every weight a little and never sets one exactly to zero, so all features stay in the model.
- **Lasso** penalizes the sum of absolute weights. It shrinks too, but it also sets some weights exactly to zero, so it chooses which features to keep.
- **Elastic net** mixes the two. It selects features like the lasso but keeps groups of similar features together instead of picking one at random.

**Choosing λ.** Too little penalty changes nothing; too much flattens the model into predicting the average. The usual way to choose is *cross-validation*: hide part of the data, fit on the rest, measure the error on the hidden part, rotate, and keep the λ with the lowest average error.

**When it helps, and how much.** It helps most when there are many features for the number of examples, when features are correlated, or when you want a small model. In this chapter's experiments, 100 examples with 200 features (10 of which matter) gave a test error of 5.90 with plain least squares and 1.71 with the lasso. With 442 patients and only 10 features, the best lasso was barely better than least squares (cross-validated error 2,981 against 2,984), and a lasso with only 5 of the 10 features stayed within one standard error of it (3,114).

**Where it is used:**

- **Genomics and medicine:** finding the few genes, out of thousands, that predict a disease from a few hundred patients.
- **Credit scoring:** short, stable scorecards that regulators and customers can read.
- **Finance:** steadier risk and return models when many assets move together.
- **Text and advertising:** models with millions of sparse word or user features (with logistic regression, chapter [12.3](../03-logistic-regression-and-glms/README.md)).
- **Neural networks:** *weight decay*, the standard penalty in deep learning, is ridge applied to every layer.
- **Recommender systems:** the penalties that stop matrix factorization from memorizing each user (chapter [12.14](../14-recommender-systems/README.md)).

**One warning that applies at every level:** a feature the lasso drops is not proven useless, and a feature it keeps is not proven to be a cause. When two features carry the same information, the lasso keeps one almost arbitrarily. One of this chapter's runs shows it splitting a weight between two identical copies of the same column.

## [L2] Formal setup

All three methods minimize the least-squares loss of chapter [12.1](../01-linear-regression/README.md) plus a penalty on the weights. Only the penalty differs, and one strength parameter λ ≥ 0 sets how much it counts.

**Data and model.** As in 12.1: n examples, d features, a target y, and predictions ŷ = b + w₁x₁ + … + w\_d x\_d. Here the intercept b is written separately from the weights w, because it is never penalized: shifting every target by a constant should shift the prediction, not change the weights.

**The objective.** This chapter uses the scaling of glmnet and of scikit-learn's Lasso and ElasticNet:

```math
\min_{b,\,\mathbf{w}} \; \frac{1}{2n}\lVert \mathbf{y} - b\mathbf{1} - X\mathbf{w} \rVert_2^2 \;+\; \lambda \Big( \alpha \lVert \mathbf{w} \rVert_1 + \frac{1-\alpha}{2} \lVert \mathbf{w} \rVert_2^2 \Big), \qquad \lVert \mathbf{w} \rVert_1 = \sum_j |w_j|, \quad \lVert \mathbf{w} \rVert_2^2 = \sum_j w_j^2
```

The mixing parameter α between 0 and 1 picks the method:

| α | Method | Penalty | What it does to the weights |
| --- | --- | --- | --- |
| 0 | Ridge | (λ/2) ‖w‖₂² | Shrinks all of them, none to exactly zero |
| 1 | Lasso | λ ‖w‖₁ | Shrinks them and sets some exactly to zero |
| Between | Elastic net | A mix of both | Selects features, but keeps correlated ones together |

**The constrained view.** Each penalized problem is equivalent to minimizing the loss alone under a budget on the weights, ‖w‖₂² ≤ t for ridge or ‖w‖₁ ≤ t for the lasso. Every λ matches some budget t, and a smaller budget means a larger λ. The derivations layer uses this picture to show why only the lasso produces exact zeros.

**Standardize first.** The penalty treats every weight alike, but a weight's size depends on its feature's units: income in dollars needs a tiny weight, income in millions a large one. So each feature is first centered and divided by its standard deviation, computed on the training data only. With centered features and a centered target, the best intercept is simply b = ȳ, the mean of the training targets, and the weights can be converted back to the original units afterwards (w\_j divided by the feature's standard deviation).

**Two parameters, several names.** Libraries agree on the shape of the problem but not on its names or scaling, and mixing them up is a common source of silent errors:

| Quantity | This chapter | scikit-learn | glmnet (R) |
| --- | --- | --- | --- |
| Penalty strength | λ | `alpha` | `lambda` |
| Lasso share of the penalty | α | `l1_ratio` | `alpha` |
| Ridge objective | (1/2n)‖r‖² + (λ/2)‖w‖² | `Ridge`: ‖r‖² + `alpha`‖w‖², so `alpha` = nλ | The chapter's form with α = 0 |
| Lasso and elastic net objective | As above | `Lasso`, `ElasticNet`: as above | As above |

Here r = y − b − Xw is the vector of residuals. The ridge row matters: scikit-learn's `Ridge` drops the 1/(2n), so a ridge strength copied from a lasso setting is off by a factor of n.

**The largest useful λ.** For the lasso there is a smallest λ at which every weight is zero:

```math
\lambda_{\max} = \frac{1}{n\,\alpha} \max_j \big| \mathbf{x}_j^\top (\mathbf{y} - \bar{y}\mathbf{1}) \big|
```

where x\_j is the j-th standardized feature column. Software computes a whole *regularization path*, the solutions for a grid of λ values from λ\_max downward, because the best λ is not known in advance. The derivations layer explains where this formula comes from.

## [L2] Worked example by hand

Take the five students of chapter [12.1](../01-linear-regression/README.md), whose least-squares line was ŷ = 2.2 + 0.6x. With λ = 2, ridge halves the slope to 0.3; the lasso sets it exactly to zero for any λ of 1.2 or more. With a single feature, both solutions fit in one line of algebra. To keep the numbers simple, the penalty here acts on the slope in points per hour, without standardizing.

**Step 1: center.** The intercept is not penalized, so subtract the means first. From 12.1: x̄ = 3 hours, ȳ = 4 points, S\_xx = Σ(x − x̄)² = 10 and S\_xy = Σ(x − x̄)(y − ȳ) = 6, with n = 5.

**Step 2: ridge.** With one weight w, the objective is (1/2n)Σ(yᵢ − ȳ − w(xᵢ − x̄))² + (λ/2)w². Setting its derivative to zero gives −S\_xy/n + w S\_xx/n + λw = 0, so

```math
w_{\text{ridge}} = \frac{S_{xy}}{S_{xx} + n\lambda} = \frac{6}{10 + 5\lambda}, \qquad b = \bar{y} - w\,\bar{x}
```

At λ = 2 the slope is 6/20 = 0.3 and the intercept 4 − 0.3 × 3 = 3.1. The penalty simply adds nλ to the denominator. The slope approaches zero as λ grows but never reaches it.

**Step 3: lasso.** The objective is (1/2n)Σ(…)² + λ|w|. The absolute value has a corner at zero, so take the two sides separately. For w > 0 the derivative is −S\_xy/n + w S\_xx/n + λ = 0, which gives w = (S\_xy/n − λ)/(S\_xx/n) = (1.2 − λ)/2, valid only while it stays positive. Once λ reaches S\_xy/n = 1.2, no positive or negative slope does better than zero, and the slope is exactly 0:

```math
w_{\text{lasso}} = \frac{\mathop{\mathrm{sign}}(S_{xy})\,\max\big(|S_{xy}|/n - \lambda,\; 0\big)}{S_{xx}/n} = \frac{\max(1.2 - \lambda,\; 0)}{2}
```

The operation in the numerator, *soft-thresholding*, is the heart of every lasso algorithm: shrink toward zero by λ, and stop at zero. Here λ\_max = |S\_xy|/n = 1.2, the formula of the formal setup with one feature.

**Step 4: the whole path.**

| λ | Ridge slope | Ridge intercept | Lasso slope | Lasso intercept |
| --- | --- | --- | --- | --- |
| 0 | 0.6000 | 2.2000 | 0.6000 | 2.2000 |
| 0.4 | [0.5000](../../part-00-orientation/04-the-map-of-the-field.md) | 2.5000 | 0.4000 | 2.8000 |
| 1.0 | 0.4000 | 2.8000 | 0.1000 | 3.7000 |
| 1.2 | [0.3750](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) | 2.8750 | 0 | 4.0000 |
| 2.0 | 0.3000 | 3.1000 | 0 | 4.0000 |
| 10.0 | 0.1000 | 3.7000 | 0 | 4.0000 |

At λ = 0 both are least squares. Ridge's slope falls smoothly and is still 0.1 at λ = 10. The lasso subtracts a fixed amount, falls faster and stops dead at zero, where the model predicts the mean score 4 for everyone.

**Step 5: how flexible is the fit?** A fit with an intercept and one free slope has 2 *degrees of freedom*. Ridge's shrinkage lowers that count: for one feature it is 1 + S\_xx/(S\_xx + nλ), which gives 2 at λ = 0, 1.5 at λ = 2 and 1.167 at λ = 10. Theory and proofs defines this quantity in general.

**Step 6: did shrinking help?** Leave each student out in turn, fit the other four, and predict the one left out. The mean squared prediction error is 1.4564 for least squares, 1.4236 for ridge at λ = 0.4, 1.4540 at λ = 1, 1.5244 at λ = 2 and 1.6537 at λ = 5. A little shrinkage helps a little and too much hurts, which is the typical shape. Five points are far too few to trust such a small difference, though: the point of this example is the arithmetic, not the choice of λ.

**Check against scikit-learn.** `Ridge(alpha=10)` returns the slope 0.3000, which is this chapter's λ = 2 because scikit-learn's ridge `alpha` is nλ = 5 × 2. `Lasso(alpha=0.4)` returns 0.4000 and `Lasso(alpha=2)` returns 0, with no conversion needed.

## [L2] Python

Six short scripts cover the chapter, all run with Python 3.15.2, NumPy 2.5.5 and scikit-learn 1.10.0; their saved outputs are in the [code bundle](code/). The main one builds the three methods from scratch, checks them against scikit-learn, and computes a lasso path, a cross-validation and the Bayesian view.

| Script | What it shows |
| --- | --- |
| `worked_example.py` | The hand calculation above, checked against scikit-learn |
| `regularization.py` | The three methods from scratch on the diabetes data, the path, cross-validation and the Bayesian view (below) |
| `sparse_recovery.py` | More features than examples, in three simulated settings (below) |
| `practice_pipeline.py` | Nested cross-validation with 65 polynomial features (in practice) |
| `timings.py` | scikit-learn on 1,000,000 rows, for the Rust comparison |
| `export_diabetes.py` | Writes the data file the Rust crate reads |

**The data.** scikit-learn's diabetes dataset is the example of the paper that introduced least angle regression (Efron, Hastie, Johnstone and Tibshirani, 2004). It has 442 patients and 10 measurements taken at baseline: age, sex, body mass index (`bmi`), average blood pressure (`bp`) and six blood serum measurements, `s1` to `s6` (total cholesterol, LDL, HDL, total cholesterol over HDL, a triglyceride measure and blood sugar). The target measures how far the disease progressed one year later.

```python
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
```

Output:

```text
diabetes: n = 442, p = 10, y mean = 152.13, y std = 77.01

ridge, lam = 1.0: max |scratch - sklearn Ridge(alpha=442)| = 1.6e-14
lasso, lam = 1.0: max |scratch - sklearn Lasso| = 3.2e-12 (47 sweeps), nonzero: sex, bmi, bp, s1, s3, s5, s6
elastic net, lam = 1.0, alpha = 0.5: max |scratch - sklearn| = 6.2e-12 (34 sweeps), 10 nonzero

  feature      OLS    ridge    lasso  elastic net
  age       -0.48     1.40     0.00     0.64
  sex      -11.41    -3.96    -9.32    -5.69
  bmi       24.73    14.57    24.83    18.10
  bp        15.43     9.59    14.09    11.41
  s1       -37.68     0.28    -4.84    -0.24
  s2        22.68    -1.40     0.00    -2.37
  s3         4.81    -7.23   -10.62    -8.22
  s4         8.42     5.58     0.00     5.30
  s5        35.73    12.51    24.42    15.45
  s6         3.22     5.32     2.56     5.06
  norm      65.54    24.33    40.51    29.26
most correlated pair: s1 and s2, r = 0.90
singular values of X: 42.2 down to 1.95 (condition number 22)
ridge effective degrees of freedom at lam = 1.0: 3.94 of 10

lasso path: lam_max = 45.160, 100 values down to 0.0452, 33961 sweeps in all
order of entry: bmi (45.16), s5 (42.12), bp (20.96), s3 (14.79), sex (5.97), s6 (4.21), s1 (3.19), s4 (0.91), s2 (0.26), age (0.24)
at the end of the path: max |w - OLS| = 7.30
ridge path: lam from 100 to 0.001; at lam = 100 the largest |w| is 0.44, and no coefficient is exactly 0 anywhere on the path: True

10-fold CV: predicting the mean gives MSE 5945
  lam_min = 1.043: CV MSE 2981 +- 147, 7 features
  lam_1se = 5.568: CV MSE 3114, 5 features: sex, bmi, bp, s3, s5
  smallest lam (0.0452, close to OLS): CV MSE 2984
  LassoCV on the same folds picks lam = 1.043 (it standardizes once on all the data, so its curve differs slightly)

BayesianRidge (evidence maximization): noise std 54.2, prior std 14.0
  equivalent ridge penalty sigma^2/tau^2 = 14.86 (lam = 0.0336); max |posterior mean - Ridge(alpha=14.86)| = 2.4e-13
  RidgeCV (efficient leave-one-out) picks alpha = 2.00 (lam = 0.0045)
```

**Reading it.** The from-scratch solvers agree with scikit-learn to 1.6 × 10⁻¹⁴ for ridge, 3.2 × 10⁻¹² for the lasso and 6.2 × 10⁻¹² for the elastic net, so they solve the same problems. At λ = 1 the lasso needs 47 sweeps over the ten weights.

**What the penalties do to the weights.** Least squares gives `s1` (total cholesterol) a weight of −37.68 and `s2` (LDL) +22.68. The two correlate at 0.90, so the fit can trade one against the other almost freely, and it does. Ridge pulls both close to zero (0.28 and −1.40) and cuts the length of the weight vector from 65.54 to 24.33; its effective degrees of freedom fall from 10 to 3.94. The lasso keeps 7 features and drops `age`, `s2` and `s4`; the elastic net keeps all ten at smaller sizes. This is not a numerical rescue: the condition number of X is only 22. It is a statistical choice to trust no single direction too much.

**The path.** At λ\_max = 45.16 every weight is zero. As λ falls, features enter one at a time: `bmi` first, then `s5`, `bp`, `s3`, `sex`, `s6`, `s1`, `s4`, `s2`, and `age` last at λ = 0.24. Warm starts make most of the 100 fits cheap, but the small-λ end needs many sweeps (33,961 in all), because coordinate descent crawls along the valley where `s1` and `s2` trade off. For the same reason, even at λ\_max/1000 the weights are still up to 7.30 away from least squares.

![As λ falls, the lasso adds features one at a time; ridge never sets a weight to zero. regularization.py · lasso_path.csv (100 values of λ) and ridge_path.csv (60 values) · 442 patients, 10 standardized features](images/1-as-falls-the-lasso-adds-features.png)

*regularization.py · lasso\_path.csv (100 values of λ) and ridge\_path.csv (60 values) · 442 patients, 10 standardized features*

The dashed lines mark the two penalties that cross-validation suggests: 7 features at the minimum, 5 under the one-standard-error rule (`sex`, `bmi`, `bp`, `s3` and `s5`). On the right, ridge shrinks every weight smoothly and cuts none off; at λ = 100 its largest weight is 0.44.

**Cross-validation.** Each of the ten folds is standardized with its own training part only. Predicting the mean scores 5,945; the best λ scores 2,981 ± 147, and the smallest λ on the grid, nearly least squares, scores 2,984. With 442 patients and 10 features the penalty hardly changes the error; what it buys here is a simpler model. `LassoCV`, given the same folds and grid, chooses the same λ = 1.043. The in-practice layer draws the whole curve.

**The Bayesian view.** Chapter [1.8](../../part-01-mathematical-foundations/08-statistics-and-inference.md) showed that a Gaussian prior w \~ N(0, τ²I) with noise variance σ² makes the most probable weights a ridge solution with scikit-learn's `alpha` = σ²/τ². `BayesianRidge` estimates both variances from the data by maximizing the *evidence*, the probability of the data with the weights averaged out: a noise standard deviation of 54.2 and a prior standard deviation of 14.0. Its weights equal `Ridge(alpha=14.86)` to 2.4 × 10⁻¹³. Efficient leave-one-out cross-validation (`RidgeCV`) prefers `alpha` = 2.00 instead. The two criteria differ sevenfold because the error is nearly flat over that range: many penalties predict about equally well.

### More features than examples

`sparse_recovery.py` simulates the setting where regularization matters most: 100 training rows and 200 features, so least squares has infinitely many exact fits (`np.linalg.lstsq` returns the one with the smallest weights). Each setting is repeated with 20 random seeds and tested on 10,000 fresh rows. The noise variance, 1.0, is the lowest test error any model can reach.

| Method | Sparse truth: test MSE | Kept (true found) | Grouped truth: test MSE | Kept (true found) | Dense truth: test MSE | Kept |
| --- | --- | --- | --- | --- | --- | --- |
| Predict 0 | 10.97 | 0 | 13.05 | 0 | 9.04 | 0 |
| Least squares, smallest weights | 5.90 (5.27–7.01) | 200 (10/10) | 2.76 (2.29–3.57) | 200 (10/10) | 6.29 (5.13–6.97) | 200 |
| Ridge, CV | 5.78 (5.13–6.59) | 200 (10/10) | 1.74 (1.45–2.74) | 200 (10/10) | 6.12 (5.13–6.63) | 200 |
| Lasso, CV | 1.71 (1.30–2.44) | 38 (10/10) | 1.18 (1.09–1.49) | 14 (8/10) | 8.88 (7.75–9.21) | 34 |
| Elastic net, CV, α = 0.5 | 2.41 (1.84–3.91) | 66 (10/10) | 1.19 (1.08–1.48) | 21 (10/10) | 8.06 (7.11–9.03) | 78 |
| Least squares on the true features only | 1.12 (1.01–1.20) | 10 | 1.12 (1.01–1.19) | 10 | 6.29 (5.13–6.97) | 200 |

Medians over the 20 seeds, with the range in parentheses. Sparse truth: 10 of the 200 features matter, with alternating signs, and neighbouring features correlate at 0.5. Grouped truth: the signal is spread evenly over 2 groups of 5 features that correlate at 0.95 within a group. Dense truth: all 200 features matter, each with weight ±0.2. The last row is an oracle that is told which features matter.

- **Sparse truth: the lasso wins.** It cuts the test error from 5.90 to 1.71, against 1.12 for the oracle, while ridge barely helps (5.78): shrinking all 200 weights cannot tell the 10 real ones from the rest. The lasso found all 10 true features but kept 38 in total. The λ that predicts best is smaller than the one that would select exactly the true features, a gap the theory layer returns to.
- **Grouped truth: the elastic net keeps the groups.** The lasso finds 8 of the 10 true features (median), the elastic net all 10, at the same error (1.18 and 1.19). Ridge does far better here (1.74) than with a sparse truth, because averaging correlated features is what it does well.
- **Dense truth: nothing does well.** Ridge is best at 6.12, and the lasso, at 8.88, is barely better than predicting 0 (9.04). With 100 examples, no method can estimate 200 real effects. This is why the lasso is described as a bet on sparsity: when the truth is sparse it wins big, and when it is not, no method would have done well anyway.

## [L3] Derivations

Ridge has a closed form that shrinks each direction of the data by its own factor. The lasso has no closed form, but its optimality conditions say exactly which weights are zero, and they lead to soft-thresholding and coordinate descent. Throughout, features are centered (and usually standardized) and y is centered, so the intercept drops out.

### 1. Ridge: set the gradient to zero

The ridge objective J(w) = (1/2n)‖y − Xw‖² + (λ/2)‖w‖² is a smooth bowl. Its gradient is −(1/n)Xᵀ(y − Xw) + λw, and setting it to zero gives

```math
(X^\top X + n\lambda I)\,\hat{\mathbf{w}}_{\text{ridge}} = X^\top \mathbf{y}, \qquad \hat{\mathbf{w}}_{\text{ridge}} = (X^\top X + n\lambda I)^{-1} X^\top \mathbf{y}
```

XᵀX has no negative eigenvalues, so every eigenvalue of XᵀX + nλI is at least nλ. For any λ > 0 the system has exactly one solution, even with more features than examples or with perfectly collinear columns. Adding a small positive amount to the diagonal of XᵀX is exactly how Hoerl and Kennard introduced ridge regression in 1970. With scikit-learn's scaling, nλ is `Ridge`'s `alpha`.

### 2. The SVD view: ridge shrinks the weak directions most

Write the thin singular value decomposition X = UDVᵀ (chapter [1.3](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md)), with singular values d₁ ≥ … ≥ d\_p, columns u\_j of U and v\_j of V. Substituting into the solution gives

```math
\hat{\mathbf{w}}_{\text{ridge}} = \sum_{j=1}^{p} \mathbf{v}_j\, \frac{d_j}{d_j^2 + n\lambda}\, \mathbf{u}_j^\top \mathbf{y}, \qquad X\hat{\mathbf{w}}_{\text{ridge}} = \sum_{j=1}^{p} \mathbf{u}_j\, \frac{d_j^2}{d_j^2 + n\lambda}\, \mathbf{u}_j^\top \mathbf{y}
```

Least squares keeps every component of the fit with factor 1. Ridge multiplies the j-th component by d\_j²/(d\_j² + nλ): close to 1 where the data vary a lot (large d\_j) and close to 0 where they barely vary (small d\_j). The weak directions are where noise dominates and where correlated features trade off against each other, so ridge damps exactly the unstable part. `ridge_svd` in the Python layer is this formula.

Summing the factors gives the *effective degrees of freedom*, the trace of the matrix that maps y to the fit:

```math
\mathop{\mathrm{df}}(\lambda) = \sum_{j=1}^{p} \frac{d_j^2}{d_j^2 + n\lambda}
```

It equals p at λ = 0 and falls toward 0 as λ grows. On the diabetes data, with singular values from 42.2 down to 1.95, it is 3.94 of 10 at λ = 1. Principal component regression keeps some directions with factor 1 and drops the rest; ridge shrinks them all smoothly instead.

### 3. The lasso: optimality at a corner

The lasso objective (1/2n)‖y − Xw‖² + λ‖w‖₁ has a corner wherever a weight is zero, so the gradient does not exist there. It is still convex, and a point is optimal when zero lies in its *subdifferential* (chapter [1.9](../../part-01-mathematical-foundations/09-optimization.md)). For each feature j:

```math
\frac{1}{n}\,\mathbf{x}_j^\top(\mathbf{y} - X\hat{\mathbf{w}}) = \lambda\, s_j, \qquad s_j = \mathop{\mathrm{sign}}(\hat{w}_j) \text{ if } \hat{w}_j \neq 0, \qquad s_j \in [-1, 1] \text{ if } \hat{w}_j = 0
```

Read it as a rule about correlations with the residual. Every feature in the model has a correlation with the residual of exactly ±λ, with the sign of its weight. Every feature out of the model has a correlation no larger than λ in size, too weak to pay its way in. At w = 0 the residual is y itself, so all weights are zero exactly when every |x\_jᵀy|/n ≤ λ; this is the λ\_max of the formal setup. The Rust crate's tests check these conditions to 10⁻¹⁰.

When two columns are identical, as `sex` and `sex²` are in the in-practice layer, any split of their combined weight satisfies the conditions, so the weights are not unique. The fitted values always are: the lasso fit is unique even when the weights are not (R. J. Tibshirani, 2013).

### 4. Coordinate descent and soft-thresholding

Fix every weight except w\_j. What remains is the one-dimensional problem of the worked example, with the *partial residual* r⁽ʲ⁾ = y − Σ\_{k≠j} x\_k w\_k in place of y. Its solution, written for the elastic net, is

```math
w_j \leftarrow \frac{S\!\left(\tfrac{1}{n}\mathbf{x}_j^\top \mathbf{r}^{(j)},\; \lambda\alpha\right)}{\tfrac{1}{n}\mathbf{x}_j^\top\mathbf{x}_j + \lambda(1-\alpha)}, \qquad S(z, t) = \mathop{\mathrm{sign}}(z)\max(|z| - t,\, 0)
```

For standardized features the denominator is 1 + λ(1 − α), which is 1 for the lasso. *Cyclic coordinate descent* applies this update to each weight in turn and repeats the sweep. It converges because the smooth part of the objective is convex and the penalty splits into one term per weight (Tseng, 2001). Friedman, Hastie and Tibshirani (2010) made it the standard algorithm, run along a decreasing grid of λ with each fit started from the previous one; that warm start is why a whole path costs little more than one fit.

An update needs x\_jᵀr⁽ʲ⁾, and there are two ways to keep it current. *Naive updates* keep the residual vector r and fix it after each change, at O(n) per update; the Python layer does this. *Covariance updates* precompute the Gram matrix G = XᵀX/n once, at O(np²), and keep c − Gw instead, at O(p) per update; the Rust crate does this, which suits many rows and few features.

Convergence is linear, and slow when features are correlated: the diabetes path needed 33,961 sweeps, most of them along the valley where `s1` and `s2` trade off. A stopping rule like "no weight moved more than 10⁻¹²" is not a promise about distance to the optimum. The Python and Rust paths, both stopped that way, differ by up to 5.0 × 10⁻⁵ in the weights, yet their objective values agree to 4.7 × 10⁻¹²: the valley floor is almost flat. Production solvers such as scikit-learn's check a duality gap instead.

### 5. Why only the lasso gives exact zeros

In the constrained view, the solution is the point of the allowed region where the least-squares contours, ellipses around the least-squares solution, first touch it. The lasso's region |w₁| + |w₂| ≤ t is a diamond with corners on the axes, and a growing ellipse usually meets a corner first. At a corner, a weight is exactly zero. Ridge's region is a disc with no corners, so its touching point lands on an axis only by coincidence.

![The contours touch the lasso's diamond at a corner, so one weight is exactly zero. geometry.py · least-squares point (1.6, 0.6), features correlating at 0.5, budget t = 1 · computed, not measured data](images/2-the-contours-touch-the-lasso-s.png)

*geometry.py · least-squares point (1.6, 0.6), features correlating at 0.5, budget t = 1 · computed, not measured data*

In more dimensions the ℓ₁ ball has many corners, edges and faces where some coordinates are zero, so exact zeros become more likely, not less.

The same contrast is explicit when the features are uncorrelated and standardized (XᵀX/n = I). Then each weight has its own one-dimensional problem, with ŵ\_j the least-squares weight:

| Method | Penalty | Solution | Effect on each weight |
| --- | --- | --- | --- |
| Ridge | (λ/2) w² | ŵ\_j / (1 + λ) | Scales every weight down by the same factor |
| Lasso | λ \|w\| | S(ŵ\_j, λ) | Subtracts λ from its size, stopping at zero |
| Best subset | λ · \[w ≠ 0\] | ŵ\_j if \|ŵ\_j\| > √(2λ), else 0 | Keeps it unchanged or deletes it |

Ridge never deletes, best subset never shrinks, and the lasso does both: it is the closest convex relative of best subset selection.

### 6. The Bayesian view: penalties are priors

Assume y = Xw + noise with independent N(0, σ²) errors. The negative log-posterior is the negative log-likelihood ‖y − Xw‖²/(2σ²) plus the negative log-prior, and minimizing it gives the most probable weights, the *MAP estimate* (chapter [1.8](../../part-01-mathematical-foundations/08-statistics-and-inference.md)).

- **Gaussian prior, w\_j \~ N(0, τ²):** the log-prior adds ‖w‖²/(2τ²). Multiplying through by σ²/n gives the ridge objective with λ = σ²/(nτ²), or scikit-learn's `alpha` = σ²/τ². The posterior is Gaussian, so this MAP estimate is also the posterior mean, and the posterior covariance σ²(XᵀX + (σ²/τ²)I)⁻¹ gives error bars.
- **Laplace prior, density proportional to exp(−|w\_j|/b):** the log-prior adds Σ|w\_j|/b, which gives the lasso with λ = σ²/(nb).

The lasso is the posterior *mode* under that prior. The posterior mean is not sparse: a Laplace prior puts no probability on exact zeros, and the Bayesian lasso of Park and Casella (2008) returns shrunken but nonzero weights with credible intervals. The zeros come from taking the mode of a distribution with a sharp peak at zero, not from believing that weights are exactly zero.

The prior also suggests how to choose λ without cross-validation: estimate σ and τ by maximizing the evidence, as `BayesianRidge` did in the Python layer (σ = 54.2, τ = 14.0, so λ = 0.0336).

### 7. The elastic net

The elastic-net penalty λ(α‖w‖₁ + (1 − α)‖w‖²/2) keeps the lasso's corners and adds ridge's curvature. For any α < 1 the objective is strictly convex, so the solution is unique even with duplicated columns. Correlated features then get similar weights, the *grouping effect* of Zou and Hastie (2005). With two identical columns, the ridge part is smallest when the weight is split equally, so the elastic net gives both the same weight where the lasso picks an arbitrary split. Experiment 2 of the Python layer showed the consequence: the elastic net found all 10 grouped features, the lasso 8.

## [L3] In practice

Put the scaling inside the pipeline, choose λ by cross-validation, and judge the whole procedure on data that played no part in choosing λ. Most mistakes with penalized models break one of those three rules, or read the lasso's choice of features as a discovery.

### A workflow that avoids most mistakes

1. Hold out a test set, or plan nested cross-validation, before looking at the data.
2. Build one pipeline: impute, encode, standardize, then the model. Every statistic, means and standard deviations included, comes from the training part only.
3. Pick the method by its bet: ridge for many small or correlated effects, lasso for a small model when few features matter, elastic net when correlated groups and selection both matter. Unsure? Cross-validate the mix too.
4. Fit the whole path and choose λ by cross-validation (`RidgeCV`, `LassoCV` and `ElasticNetCV` in scikit-learn, `cv.glmnet` in R).
5. Take the minimum for the best prediction, or the one-standard-error rule for a simpler model that predicts almost as well.
6. Measure final performance with nested cross-validation or the held-out test set, never with the cross-validation score that chose λ.
7. Refit on all the training data with the chosen λ, and report weights in the features' own units.

### Choosing λ

The cross-validation curve is the tool. Most of it is flat, and the flat part is the honest message: many penalties predict about equally well.

![Any λ below 5.6 predicts within one SE of the best: the one-SE rule keeps 5 features. regularization.py · lasso_cv.csv · 10 folds, each standardized on its own training part · 442 patients](images/3-any-below-5-6-predicts-within.png)

*regularization.py · lasso\_cv.csv · 10 folds, each standardized on its own training part · 442 patients*

The minimum, at λ = 1.04 with 7 features, is the best estimate of the best λ, but it is an estimate with an error bar. The *one-standard-error rule* takes the largest λ whose error is within one standard error of the minimum: the simplest model the data cannot tell apart from the best. glmnet reports both as `lambda.min` and `lambda.1se`; scikit-learn's `LassoCV` returns only the minimum, so the rule takes a few lines of your own, as in `regularization.py`.

For ridge there is a shortcut. Leave-one-out error has a closed form for any linear smoother, so `RidgeCV` by default scores every candidate `alpha` by efficient leave-one-out cross-validation at almost the cost of one fit. The alternative to cross-validation is the Bayesian route of the derivations layer: estimate the noise and prior variances by maximizing the evidence, as `BayesianRidge` does.

### Scaling, the intercept and categories

- **Standardize, then penalize.** Without it the penalty depends on units, and a feature measured in millimetres is punished far less than the same feature in metres. glmnet standardizes by default and reports weights in the original units; scikit-learn leaves scaling to you, so put a `StandardScaler` in the pipeline.
- **Never penalize the intercept.** Libraries handle this when the intercept is fitted separately; if you add a column of ones yourself, it gets penalized like any other feature.
- **Categories.** A one-hot encoded category becomes several columns that the lasso may keep or drop one by one, and the result depends on which level is the reference. If a category should enter or leave the model as a whole, the *group lasso* penalizes its columns together.

### A complete example: nested cross-validation with 65 features

The diabetes data again, now with every square and pairwise product of the 10 features: 65 columns. The outer loop estimates test error; inside each outer training part, the `*CV` estimator chooses the penalty by its own 5-fold cross-validation.

```python
"""A complete workflow: penalized regression on 65 polynomial features, scored by nested cross-validation.

The outer loop (5 folds x 4 repeats) estimates test error; the inner loop inside each *CV
estimator chooses the penalty using the outer training part only. Scaling sits inside the
pipeline, so no statistic of a test fold ever reaches the model.
"""

import time
import warnings

import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import ElasticNetCV, LassoCV, LinearRegression, RidgeCV
from sklearn.model_selection import RepeatedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
data = load_diabetes(scaled=False)
X, y = data.data, data.target
names = ["age", "sex", "bmi", "bp", "s1", "s2", "s3", "s4", "s5", "s6"]
poly = PolynomialFeatures(degree=2, include_bias=False)
print(
    f"{X.shape[0]} patients, {X.shape[1]} features -> {poly.fit(X).n_output_features_} "
    "with squares and pairwise products"
)

outer = RepeatedKFold(n_splits=5, n_repeats=4, random_state=0)
inner = 5
models = {
    "least squares, 10 features": make_pipeline(StandardScaler(), LinearRegression()),
    "least squares, 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False), StandardScaler(), LinearRegression()
    ),
    "ridge (RidgeCV), 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False),
        StandardScaler(),
        RidgeCV(alphas=np.logspace(-2, 4, 61)),
    ),
    "lasso (LassoCV), 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False),
        StandardScaler(),
        LassoCV(cv=inner, max_iter=100_000, random_state=0),
    ),
    "elastic net (ElasticNetCV), 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False),
        StandardScaler(),
        ElasticNetCV(
            l1_ratio=[0.1, 0.5, 0.9, 0.95, 1.0],
            cv=inner,
            max_iter=100_000,
            random_state=0,
        ),
    ),
}
print(
    f"\nnested CV: 20 outer test folds (5 folds x 4 repeats), penalty chosen by {inner}-fold CV inside each"
)
print(f"  {'model':40s} {'test MSE':>16s} {'test R2':>14s}")
for name, model in models.items():
    t = time.perf_counter()
    cv = cross_validate(model, X, y, cv=outer, scoring=("neg_mean_squared_error", "r2"))
    mse, r2 = -cv["test_neg_mean_squared_error"], cv["test_r2"]
    se = lambda a: a.std(ddof=1) / np.sqrt(len(a))
    print(
        f"  {name:40s} {mse.mean():7.0f} +- {se(mse):4.0f}   {r2.mean():.3f} +- {se(r2):.3f}"
        f"   ({time.perf_counter() - t:.1f} s)"
    )

# Refit the lasso pipeline on all the data to see what it keeps.
final = models["lasso (LassoCV), 65 features"].fit(X, y)
lasso = final[-1]
feat = final[0].get_feature_names_out(names)
kept = np.flatnonzero(lasso.coef_)
print(
    f"\nlasso refit on all {len(y)} patients: lambda = {lasso.alpha_:.3f}, keeps {len(kept)} of {len(feat)}:"
)
order = kept[np.argsort(-np.abs(lasso.coef_[kept]))]
print("  " + ", ".join(f"{feat[j]} {lasso.coef_[j]:+.1f}" for j in order))
enet = models["elastic net (ElasticNetCV), 65 features"].fit(X, y)[-1]
print(
    f"elastic net refit: l1_ratio = {enet.l1_ratio_}, lambda = {enet.alpha_:.3f}, "
    f"{np.count_nonzero(enet.coef_)} nonzero"
)
ridge = models["ridge (RidgeCV), 65 features"].fit(X, y)[-1]
print(
    f"ridge refit: alpha = {ridge.alpha_:.1f} (lambda = {ridge.alpha_ / len(y):.3f} in the chapter's scaling)"
)
```

Output (the fourth of four runs):

```text
442 patients, 10 features -> 65 with squares and pairwise products

nested CV: 20 outer test folds (5 folds x 4 repeats), penalty chosen by 5-fold CV inside each
  model                                            test MSE        test R2
  least squares, 10 features                  2994 +-   91   0.491 +- 0.016   (0.0 s)
  least squares, 65 features                  3635 +-  118   0.380 +- 0.023   (0.1 s)
  ridge (RidgeCV), 65 features                3008 +-   81   0.489 +- 0.014   (0.3 s)
  lasso (LassoCV), 65 features                3014 +-   86   0.487 +- 0.015   (8.7 s)
  elastic net (ElasticNetCV), 65 features     3010 +-   83   0.488 +- 0.015   (17.3 s)

lasso refit on all 442 patients: lambda = 0.259, keeps 22 of 65:
  age sex +30.5, bmi bp +28.4, sex^2 -27.5, age -26.0, s5 +21.1, s2 s5 +19.7, s4 s6 +18.8, s1 -18.5, age^2 +10.8, s1 s4 -10.5, bmi^2 +5.6, sex s4 -4.6, bmi s5 +3.7, bmi s3 -3.5, sex s2 -3.0, age s2 -3.0, sex -2.4, sex bmi +2.2, s3 s5 +2.1, s6 -1.9, s3 s6 -0.7, s3 s4 -0.3
elastic net refit: l1_ratio = 1.0, lambda = 0.259, 22 nonzero
ridge refit: alpha = 20.0 (lambda = 0.045 in the chapter's scaling)
```

**Reading it.**

- **Too many features hurt least squares.** On the 10 original features its test error is 2,994 (R² 0.491). Given all 65 columns, it fits noise and the error rises to 3,635 (R² 0.380).
- **The penalties undo the damage, and no more.** Ridge (3,008), the lasso (3,014) and the elastic net (3,010) bring the 65-column model back to the level of the 10-feature one, but none beats it: the squares and products carry almost no extra signal. A penalty limits the cost of features that do not help; it cannot create signal that is not there.
- **Tuning has a price.** The lasso and elastic-net searches took 8.4–9.5 s and 15.7–18.2 s across four runs, against 0.3–0.5 s for ridge with its leave-one-out shortcut. The elastic-net search tried five mixes and settled on the pure lasso (`l1_ratio` = 1.0).
- **Read the kept features with care.** The refit keeps 22 of 65 terms, and the third largest is `sex^2` at −27.5, with `sex` itself at −2.4. `sex` takes only the values 1 and 2, so sex² = 3 × sex − 2 exactly: after standardization the two columns are identical, and the lasso split one weight between them arbitrarily. Remove such duplicates before fitting (squares of 0/1 or two-level features always are), or use an elastic net with α < 1, which splits the weight evenly.

### Reading the weights correctly

- **They are biased toward zero, by design.** Do not report penalized weights as effect sizes. Refitting least squares on the selected features (the *relaxed lasso* idea) removes most of the shrinkage, at the cost of the variance the penalty was buying.
- **Standard errors and p-values from a refit are wrong.** The features were selected because they looked strong in this sample, so ordinary tests are too optimistic. Valid inference after selection is a research topic of its own (frontier layer).
- **The selected set is unstable.** Rerun on another sample, or another fold, and correlated features swap in and out. *Stability selection* (Meinshausen and Bühlmann, 2010) keeps the features chosen in most of many subsamples.

### Common mistakes

- Copying a penalty between libraries without converting: scikit-learn's `Ridge` `alpha` is nλ, and glmnet standardizes y internally for Gaussian models before building its λ grid, so its λ values match other software only for standardized y.
- Standardizing, or selecting features, on all the data before cross-validation, which leaks the test folds into the model.
- Reporting the cross-validation error that chose λ as the final error. It is biased low; use nested cross-validation or a test set.
- Reading a zero weight as "no effect", or a nonzero one as a cause.
- Ignoring `ConvergenceWarning`. Standardize the features, raise `max_iter`, or loosen `tol` knowingly; an unconverged fit is not the model you think you have.
- Using the lasso when many features each matter a little. Experiment 3 of the Python layer shows what happens; use ridge, or let `ElasticNetCV` choose the mix.

## [L3–L4] Rust

A dependency-free crate, `regularize-rs`, reproduces the hand calculation and the Python coefficients and passes seven tests. On one core it builds the Gram matrix of 1,000,000 rows × 10 features in one streaming pass of 49–92 ms; after that, the whole 100-value lasso path takes 0.05–0.07 ms. A second crate, `regularize-ext`, takes the library route through linfa-elasticnet. Everything was built with Rust 1.100.1 (edition 2024), and clippy, run with warnings as errors, reports nothing.

### Design

- **One pass, then p × p.** For many rows and few features, every fit needs only G = XᵀX/n and c = Xᵀy/n of the standardized data. `GramBuilder` accumulates them row by row, so the data never has to sit in memory as a matrix, and every later fit costs O(p²) per sweep whatever n is.
- **Shifted sums.** Raw sums of squares lose most of their digits when means are large (chapter [12.1](../01-linear-regression/README.md), at scale). The builder sums deviations from the first row instead, which centers the data approximately at no extra cost; a test checks a variance at a mean of 10⁹.
- **Covariance updates.** `elastic_net` keeps r = c − Gw current, so a coordinate update costs O(p), and it accepts a warm start. `path` runs it from λ\_max downward. `ridge` solves (G + λI)w = c by Cholesky.
- **Errors as values.** Empty data, wrong lengths, constant features, invalid parameters, a singular system and non-convergence are all variants of `FitError`, never panics.

### The library: `src/lib.rs`

```rust
//! Ridge, lasso and elastic net from scratch, with no dependencies.
//!
//! One streaming pass over the rows builds the Gram matrix of the centered (and
//! usually standardized) features. Every fit after that works on that p x p summary,
//! so its cost no longer depends on the number of rows. The objective uses glmnet's
//! scaling, the same as scikit-learn's Lasso and ElasticNet:
//!
//!   1/(2n) ||y - b - Xw||^2 + lam * (alpha ||w||_1 + (1 - alpha)/2 ||w||^2)
//!
//! alpha = 0 is ridge, alpha = 1 is the lasso. The intercept b is never penalized.

use std::fmt;

#[derive(Debug, Clone, PartialEq)]
pub enum FitError {
    EmptyData,
    DimensionMismatch {
        expected: usize,
        found: usize,
    },
    /// The feature never varies, so it cannot be standardized.
    ConstantFeature(usize),
    InvalidParameter(&'static str),
    /// G + lam I is not positive definite (lam = 0 with collinear features).
    Singular,
    /// The sweeps hit their limit before the largest weight change fell below `tol`.
    NoConvergence {
        sweeps: usize,
    },
}

impl fmt::Display for FitError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FitError::EmptyData => write!(f, "no rows were added"),
            FitError::DimensionMismatch { expected, found } => {
                write!(f, "expected {expected} values, found {found}")
            }
            FitError::ConstantFeature(j) => write!(f, "feature {j} is constant"),
            FitError::InvalidParameter(msg) => write!(f, "invalid parameter: {msg}"),
            FitError::Singular => write!(f, "the system is singular; use lam > 0"),
            FitError::NoConvergence { sweeps } => write!(f, "no convergence in {sweeps} sweeps"),
        }
    }
}

impl std::error::Error for FitError {}

/// How the features are scaled before the penalty is applied.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Scaling {
    /// Center and divide by the standard deviation: the usual choice.
    Standardize,
    /// Center only: the penalty acts on the weights in the data's own units.
    CenterOnly,
}

/// Accumulates the sums one row at a time. The sums are taken around the first
/// row (a shift), which avoids the cancellation of raw sums when means are large.
pub struct GramBuilder {
    p: usize,
    n: usize,
    shift_x: Vec<f64>,
    shift_y: f64,
    sx: Vec<f64>,
    sy: f64,
    sxx: Vec<f64>, // upper triangle of the p x p matrix, row-major
    sxy: Vec<f64>,
    syy: f64,
    d: Vec<f64>, // scratch for the shifted row, reused so add() never allocates
}

impl GramBuilder {
    pub fn new(p: usize) -> Self {
        GramBuilder {
            p,
            n: 0,
            shift_x: vec![0.0; p],
            shift_y: 0.0,
            sx: vec![0.0; p],
            sy: 0.0,
            sxx: vec![0.0; p * p],
            sxy: vec![0.0; p],
            syy: 0.0,
            d: vec![0.0; p],
        }
    }

    pub fn add(&mut self, x: &[f64], y: f64) -> Result<(), FitError> {
        let p = self.p;
        if x.len() != p {
            return Err(FitError::DimensionMismatch {
                expected: p,
                found: x.len(),
            });
        }
        if self.n == 0 {
            self.shift_x.copy_from_slice(x);
            self.shift_y = y;
        }
        let e = y - self.shift_y;
        for ((d, a), s) in self.d.iter_mut().zip(x).zip(&self.shift_x) {
            *d = a - s;
        }
        let d = &self.d;
        for i in 0..p {
            let di = d[i];
            self.sx[i] += di;
            self.sxy[i] += di * e;
            let row = &mut self.sxx[i * p..(i + 1) * p];
            for j in i..p {
                row[j] += di * d[j];
            }
        }
        self.sy += e;
        self.syy += e * e;
        self.n += 1;
        Ok(())
    }

    pub fn finish(&self, scaling: Scaling) -> Result<Gram, FitError> {
        let (p, n) = (self.p, self.n);
        if n == 0 {
            return Err(FitError::EmptyData);
        }
        let nf = n as f64;
        // Centered sums: C_ij = S_ij - S_i S_j / n (the shift cancels out).
        let cov = |i: usize, j: usize| {
            let (a, b) = if i <= j { (i, j) } else { (j, i) };
            (self.sxx[a * p + b] - self.sx[a] * self.sx[b] / nf) / nf
        };
        let mut scale = vec![1.0; p];
        for (j, s) in scale.iter_mut().enumerate() {
            let var = cov(j, j);
            if var <= 0.0 {
                return Err(FitError::ConstantFeature(j));
            }
            if scaling == Scaling::Standardize {
                *s = var.sqrt();
            }
        }
        let mut g = vec![0.0; p * p];
        for i in 0..p {
            for j in 0..p {
                g[i * p + j] = cov(i, j) / (scale[i] * scale[j]);
            }
            if scaling == Scaling::Standardize {
                g[i * p + i] = 1.0; // exact, not 1 +- rounding
            }
        }
        let c = (0..p)
            .map(|j| (self.sxy[j] - self.sx[j] * self.sy / nf) / nf / scale[j])
            .collect();
        Ok(Gram {
            p,
            n,
            mean: (0..p).map(|j| self.shift_x[j] + self.sx[j] / nf).collect(),
            scale,
            y_mean: self.shift_y + self.sy / nf,
            y_var: (self.syy - self.sy * self.sy / nf) / nf,
            g,
            c,
        })
    }
}

/// Everything a fit needs, in the scaled units: G = X^T X / n and c = X^T y / n.
#[derive(Debug, Clone)]
pub struct Gram {
    pub p: usize,
    pub n: usize,
    pub mean: Vec<f64>,
    pub scale: Vec<f64>,
    pub y_mean: f64,
    pub y_var: f64,
    pub g: Vec<f64>,
    pub c: Vec<f64>,
}

impl Gram {
    /// The smallest lam at which every weight is zero (needs alpha > 0).
    pub fn lambda_max(&self, alpha: f64) -> Result<f64, FitError> {
        if alpha.is_nan() || alpha <= 0.0 || alpha > 1.0 {
            return Err(FitError::InvalidParameter("alpha must be in (0, 1]"));
        }
        Ok(self.c.iter().fold(0.0, |m: f64, v| m.max(v.abs())) / alpha)
    }

    /// The penalized objective at w (scaled units), for checks and tests.
    pub fn objective(&self, w: &[f64], lam: f64, alpha: f64) -> f64 {
        let p = self.p;
        let gw: Vec<f64> = (0..p)
            .map(|i| dot(&self.g[i * p..(i + 1) * p], w))
            .collect();
        let loss = 0.5 * (self.y_var - 2.0 * dot(&self.c, w) + dot(w, &gw));
        let l1: f64 = w.iter().map(|v| v.abs()).sum();
        loss + lam * (alpha * l1 + 0.5 * (1.0 - alpha) * dot(w, w))
    }

    /// Converts scaled weights to a model in the data's own units.
    pub fn to_model(&self, w: &[f64]) -> LinearModel {
        let weights: Vec<f64> = w.iter().zip(&self.scale).map(|(v, s)| v / s).collect();
        let intercept = self.y_mean - dot(&weights, &self.mean);
        LinearModel { intercept, weights }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct LinearModel {
    pub intercept: f64,
    pub weights: Vec<f64>,
}

impl LinearModel {
    pub fn predict(&self, x: &[f64]) -> f64 {
        self.intercept + dot(&self.weights, x)
    }
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// S(z, t) = sign(z) max(|z| - t, 0): the lasso's one-dimensional solution.
pub fn soft_threshold(z: f64, t: f64) -> f64 {
    if z > t {
        z - t
    } else if z < -t {
        z + t
    } else {
        0.0
    }
}

/// Ridge in closed form: solve (G + lam I) w = c by a Cholesky factorization.
pub fn ridge(gram: &Gram, lam: f64) -> Result<Vec<f64>, FitError> {
    if lam.is_nan() || lam < 0.0 {
        return Err(FitError::InvalidParameter("lam must be >= 0"));
    }
    let p = gram.p;
    let mut a = gram.g.clone();
    for j in 0..p {
        a[j * p + j] += lam;
    }
    // In place: the lower triangle of `a` becomes L, with A = L L^T.
    for j in 0..p {
        let d = a[j * p + j] - (0..j).map(|k| a[j * p + k] * a[j * p + k]).sum::<f64>();
        if d <= 1e-12 * (1.0 + gram.g[j * p + j]) {
            return Err(FitError::Singular);
        }
        let ljj = d.sqrt();
        a[j * p + j] = ljj;
        for i in j + 1..p {
            let s = a[i * p + j] - (0..j).map(|k| a[i * p + k] * a[j * p + k]).sum::<f64>();
            a[i * p + j] = s / ljj;
        }
    }
    let mut z = gram.c.clone(); // forward: L z = c
    for i in 0..p {
        z[i] = (z[i] - (0..i).map(|k| a[i * p + k] * z[k]).sum::<f64>()) / a[i * p + i];
    }
    for i in (0..p).rev() {
        // backward: L^T w = z
        z[i] = (z[i] - (i + 1..p).map(|k| a[k * p + i] * z[k]).sum::<f64>()) / a[i * p + i];
    }
    Ok(z)
}

/// Stopping rule for coordinate descent.
#[derive(Debug, Clone, Copy)]
pub struct Solver {
    /// Stop when no weight moved by more than this in a full sweep.
    pub tol: f64,
    pub max_sweeps: usize,
}

impl Default for Solver {
    fn default() -> Self {
        Solver {
            tol: 1e-10,
            max_sweeps: 100_000,
        }
    }
}

/// Elastic net by cyclic coordinate descent on the Gram matrix ("covariance updates").
/// `w` is the starting point (a warm start) and is overwritten with the solution.
/// Returns the number of full sweeps. Each coordinate update costs O(p), whatever n is.
pub fn elastic_net(
    gram: &Gram,
    lam: f64,
    alpha: f64,
    w: &mut [f64],
    solver: Solver,
) -> Result<usize, FitError> {
    let p = gram.p;
    if lam.is_nan() || lam < 0.0 || !(0.0..=1.0).contains(&alpha) {
        return Err(FitError::InvalidParameter(
            "need lam >= 0 and 0 <= alpha <= 1",
        ));
    }
    if w.len() != p {
        return Err(FitError::DimensionMismatch {
            expected: p,
            found: w.len(),
        });
    }
    let (l1, l2) = (lam * alpha, lam * (1.0 - alpha));
    // r = c - G w: the negative gradient of the loss, kept current after every update.
    let mut r: Vec<f64> = (0..p)
        .map(|j| gram.c[j] - dot(&gram.g[j * p..(j + 1) * p], w))
        .collect();
    for sweep in 1..=solver.max_sweeps {
        let mut max_change: f64 = 0.0;
        for j in 0..p {
            let gjj = gram.g[j * p + j];
            let old = w[j];
            let new = soft_threshold(r[j] + gjj * old, l1) / (gjj + l2);
            if new != old {
                let delta = new - old;
                for (rk, gjk) in r.iter_mut().zip(&gram.g[j * p..(j + 1) * p]) {
                    *rk -= gjk * delta; // G is symmetric: row j = column j
                }
                w[j] = new;
                max_change = max_change.max(delta.abs());
            }
        }
        if max_change < solver.tol {
            return Ok(sweep);
        }
    }
    Err(FitError::NoConvergence {
        sweeps: solver.max_sweeps,
    })
}

/// One point of a regularization path.
#[derive(Debug, Clone)]
pub struct PathPoint {
    pub lambda: f64,
    pub weights: Vec<f64>,
    pub sweeps: usize,
}

/// The path on a log grid from lambda_max down to lambda_max * ratio, each fit
/// warm-started from the previous one, as glmnet and scikit-learn do.
pub fn path(
    gram: &Gram,
    alpha: f64,
    n_lambdas: usize,
    ratio: f64,
    solver: Solver,
) -> Result<Vec<PathPoint>, FitError> {
    if n_lambdas < 2 || ratio.is_nan() || ratio <= 0.0 || ratio >= 1.0 {
        return Err(FitError::InvalidParameter(
            "need n_lambdas >= 2 and 0 < ratio < 1",
        ));
    }
    let lam_max = gram.lambda_max(alpha)?;
    let mut w = vec![0.0; gram.p];
    let mut out = Vec::with_capacity(n_lambdas);
    for k in 0..n_lambdas {
        let lambda = lam_max * ratio.powf(k as f64 / (n_lambdas - 1) as f64);
        let sweeps = elastic_net(gram, lambda, alpha, &mut w, solver)?;
        out.push(PathPoint {
            lambda,
            weights: w.clone(),
            sweeps,
        });
    }
    Ok(out)
}
```

The tests module at the end of the file (in the [code bundle](code/)) has seven tests: the soft-threshold function; the worked example (ridge 3.1 + 0.3x at λ = 2, lasso 2.8 + 0.4x at λ = 0.4, λ\_max = 1.2); all weights zero just above λ\_max and exactly one nonzero just below; the optimality conditions of the derivations layer to 10⁻¹⁰ on a random problem; the elastic net at α = 0 against the Cholesky ridge to 10⁻¹²; a variance computed correctly at a mean of 10⁹; and the error cases.

```text
test tests::bad_input_is_reported ... ok
test tests::elastic_net_with_alpha_zero_is_ridge ... ok
test tests::everything_is_zero_above_lambda_max ... ok
test tests::large_means_do_not_destroy_the_variance ... ok
test tests::lasso_solution_satisfies_the_optimality_conditions ... ok
test tests::soft_threshold_shrinks_and_zeroes ... ok
test tests::worked_example_matches_the_hand_calculation ... ok
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### A program that uses it: `src/main.rs`

The program fits the worked example, the diabetes data with its whole lasso path checked against Python's, and a 1,000,000 × 10 problem in which 4 features matter.

```rust
use regularize_rs::{GramBuilder, Scaling, Solver, elastic_net, path, ridge};
use std::time::Instant;

const NAMES: [&str; 10] = [
    "age", "sex", "bmi", "bp", "s1", "s2", "s3", "s4", "s5", "s6",
];

fn read_csv(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut rows = Vec::new();
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        rows.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok(rows)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. The worked example: five students, penalty on the slope in hours.
    let mut b = GramBuilder::new(1);
    for (x, y) in [(1.0, 2.0), (2.0, 4.0), (3.0, 5.0), (4.0, 4.0), (5.0, 5.0)] {
        b.add(&[x], y)?;
    }
    let g = b.finish(Scaling::CenterOnly)?;
    for lam in [0.4, 2.0] {
        let r = g.to_model(&ridge(&g, lam)?);
        let mut w = vec![0.0];
        elastic_net(&g, lam, 1.0, &mut w, Solver::default())?;
        let l = g.to_model(&w);
        println!(
            "lambda = {lam}: ridge {:.4} + {:.4} x, lasso {:.4} + {:.4} x",
            r.intercept, r.weights[0], l.intercept, l.weights[0]
        );
    }

    // 2. Diabetes: one pass builds the Gram matrix, then the whole lasso path.
    let rows = read_csv("../python/diabetes.csv")?;
    let mut b = GramBuilder::new(10);
    for row in &rows {
        b.add(&row[..10], row[10])?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let tight = Solver {
        tol: 1e-12,
        ..Solver::default()
    };
    let w_ridge = ridge(&g, 1.0)?;
    let mut w_lasso = vec![0.0; 10];
    let sweeps = elastic_net(&g, 1.0, 1.0, &mut w_lasso, tight)?;
    println!("\ndiabetes, lambda = 1 (standardized units), lasso in {sweeps} sweeps");
    println!("  feature    ridge    lasso");
    for j in 0..10 {
        println!("  {:6} {:8.2} {:8.2}", NAMES[j], w_ridge[j], w_lasso[j]);
    }
    let pts = path(&g, 1.0, 100, 1e-3, tight)?;
    let reference = read_csv("../python/lasso_path.csv")?;
    let max_diff = pts
        .iter()
        .zip(&reference)
        .flat_map(|(pt, r)| pt.weights.iter().zip(&r[1..]).map(|(a, b)| (a - b).abs()))
        .fold(0.0, f64::max);
    let max_gap = pts
        .iter()
        .zip(&reference)
        .map(|(pt, r)| {
            let (ours, theirs) = (
                g.objective(&pt.weights, pt.lambda, 1.0),
                g.objective(&r[1..], pt.lambda, 1.0),
            );
            (ours - theirs).abs() / theirs
        })
        .fold(0.0, f64::max);
    let total: usize = pts.iter().map(|pt| pt.sweeps).sum();
    println!(
        "lasso path, 100 lambdas from {:.3}: {total} sweeps, max |Rust - Python| = {max_diff:.1e}",
        pts[0].lambda
    );
    println!("  objective values agree to {max_gap:.1e} (relative)");

    // 3. Scale: 1,000,000 rows x 10 features, of which 4 matter.
    let (n, d) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w = [3.0, -2.0, 0.0, 0.0, 1.5, 0.0, 0.0, 0.0, 0.5, 0.0];
    let data: Vec<f64> = (0..n * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = data
        .chunks_exact(d)
        .map(|row| 1.0 + row.iter().zip(&true_w).map(|(a, b)| a * b).sum::<f64>() + uniform())
        .collect();

    let t = Instant::now();
    let mut b = GramBuilder::new(d);
    for (row, &y) in data.chunks_exact(d).zip(&targets) {
        b.add(row, y)?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let t_gram = t.elapsed().as_secs_f64();
    let t = Instant::now();
    let pts = path(&g, 1.0, 100, 1e-3, Solver::default())?;
    let t_path = t.elapsed().as_secs_f64();
    let t = Instant::now();
    let lam_max = g.lambda_max(1.0)?;
    let mut ridges = Vec::with_capacity(100);
    for k in 0..100 {
        ridges.push(ridge(&g, lam_max * 1e-3f64.powf(k as f64 / 99.0))?);
    }
    let t_ridge = t.elapsed().as_secs_f64();
    println!(
        "\n1,000,000 x 10: one pass to build the Gram matrix in {:.1} ms",
        t_gram * 1e3
    );
    println!(
        "  lasso path, 100 lambdas: {:.3} ms ({} sweeps)",
        t_path * 1e3,
        pts.iter().map(|pt| pt.sweeps).sum::<usize>()
    );
    println!("  ridge, the same 100 lambdas: {:.3} ms", t_ridge * 1e3);
    let last = g.to_model(&pts[99].weights);
    let support: Vec<&str> = (0..d)
        .filter(|&j| pts[60].weights[j] != 0.0)
        .map(|j| ["x0", "x1", "x2", "x3", "x4", "x5", "x6", "x7", "x8", "x9"][j])
        .collect();
    let max_err = last
        .weights
        .iter()
        .zip(&true_w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!(
        "  at lambda = {:.4} the lasso keeps {}; at the end of the path max |w - w_true| = {max_err:.4}",
        pts[60].lambda,
        support.join(", ")
    );
    Ok(())
}
```

Output (the fourth of four runs):

```text
lambda = 0.4: ridge 2.5000 + 0.5000 x, lasso 2.8000 + 0.4000 x
lambda = 2: ridge 3.1000 + 0.3000 x, lasso 4.0000 + 0.0000 x

diabetes, lambda = 1 (standardized units), lasso in 47 sweeps
  feature    ridge    lasso
  age        1.40     0.00
  sex       -3.96    -9.32
  bmi       14.57    24.83
  bp         9.59    14.09
  s1         0.28    -4.84
  s2        -1.40     0.00
  s3        -7.23   -10.62
  s4         5.58     0.00
  s5        12.51    24.42
  s6         5.32     2.56
lasso path, 100 lambdas from 45.160: 33960 sweeps, max |Rust - Python| = 5.0e-5
  objective values agree to 4.7e-12 (relative)

1,000,000 x 10: one pass to build the Gram matrix in 52.5 ms
  lasso path, 100 lambdas: 0.050 ms (383 sweeps)
  ridge, the same 100 lambdas: 0.050 ms
  at lambda = 0.0132 the lasso keeps x0, x1, x4, x8; at the end of the path max |w - w_true| = 0.0046
```

**Reading it.** The worked example comes out exactly as by hand, and the diabetes weights match the ridge and lasso columns of the Python layer. The path differs from Python's by up to 5.0 × 10⁻⁵ in the weights but only 4.7 × 10⁻¹² in the objective, the flat-valley effect of the derivations layer. On the million rows, the lasso at λ = 0.0132 keeps exactly the four features that matter, and at the end of the path the weights are within 0.0046 of the truth.

### The library route: linfa-elasticnet

The second crate, `regularize-ext`, solves the same problems with linfa 0.9.0 and linfa-elasticnet 0.9.0 (on ndarray 0.16). linfa-elasticnet minimizes the same objective, with `penalty` for λ and `l1_ratio` for α, by coordinate descent with naive updates over the rows.

```rust
//! The library route: linfa-elasticnet 0.9 on the same problems as the regularize-rs crate.
//! linfa-elasticnet uses the same objective scaling, with naive coordinate descent over the rows.

use linfa::prelude::*;
use linfa_elasticnet::ElasticNet;
use ndarray::{Array1, Array2};
use regularize_rs::{GramBuilder, Scaling, Solver, elastic_net, ridge};
use std::time::Instant;

type Data = (Array2<f64>, Array1<f64>);

fn read_csv(path: &str) -> Result<Data, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .skip(1)
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let p = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), p), |(i, j)| rows[i][j]);
    let y = rows.iter().map(|r| r[p]).collect();
    Ok((x, y))
}

fn mse(x: &Array2<f64>, y: &Array1<f64>, w: &Array1<f64>, b: f64) -> f64 {
    let r = y - &(x.dot(w) + b);
    r.dot(&r) / y.len() as f64
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. Diabetes, standardized: linfa against the Gram-based crate at lambda = 1.
    let (x_raw, y) = read_csv("../python/diabetes.csv")?;
    let (n, p) = x_raw.dim();
    let mut b = GramBuilder::new(p);
    for (row, &t) in x_raw.rows().into_iter().zip(&y) {
        b.add(&row.to_vec(), t)?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let xs = Array2::from_shape_fn((n, p), |(i, j)| (x_raw[[i, j]] - g.mean[j]) / g.scale[j]);
    let yc = y.mapv(|v| v - g.y_mean);
    let data = Dataset::new(xs.clone(), yc.clone());
    for (name, alpha) in [("ridge", 0.0), ("elastic net", 0.5), ("lasso", 1.0)] {
        let model = ElasticNet::params()
            .penalty(1.0)
            .l1_ratio(alpha)
            .with_intercept(false)
            .tolerance(1e-12)
            .max_iterations(100_000)
            .fit(&data)?;
        let ours = if alpha == 0.0 {
            ridge(&g, 1.0)?
        } else {
            let mut w = vec![0.0; p];
            let tight = Solver {
                tol: 1e-13,
                ..Solver::default()
            };
            elastic_net(&g, 1.0, alpha, &mut w, tight)?;
            w
        };
        let diff = model
            .hyperplane()
            .iter()
            .zip(&ours)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max);
        println!(
            "{name:11} lambda = 1: max |linfa - regularize-rs| = {diff:.1e} ({} sweeps)",
            model.n_steps()
        );
    }

    let r = ElasticNet::ridge()
        .penalty(1.0)
        .with_intercept(false)
        .fit(&data)?;
    println!(
        "ridge with default settings: {} sweeps (max_iterations defaults to 1,000), duality gap {:.1e}",
        r.n_steps(),
        r.duality_gap()
    );

    // 2. An intercept with uncentered features: linfa centers y but uses X as given.
    let xc = Array2::from_shape_fn((n, p), |(i, j)| x_raw[[i, j]] - g.mean[j]);
    for (label, x) in [("uncentered", &x_raw), ("centered", &xc)] {
        let m = ElasticNet::params()
            .penalty(1e-6)
            .l1_ratio(1.0)
            .tolerance(1e-12)
            .max_iterations(1_000_000)
            .fit(&Dataset::new(x.clone(), y.clone()))?;
        println!(
            "with_intercept(true), {label:10} features, lambda = 1e-6: training MSE {:.1}",
            mse(x, &y, m.hyperplane(), m.intercept())
        );
    }

    // 3. Scale: the crate's 1,000,000 x 10 problem, one lasso fit at the path's 61st lambda.
    let (rows, d) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w = [3.0, -2.0, 0.0, 0.0, 1.5, 0.0, 0.0, 0.0, 0.5, 0.0];
    let flat: Vec<f64> = (0..rows * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = flat
        .chunks_exact(d)
        .map(|row| 1.0 + row.iter().zip(&true_w).map(|(a, b)| a * b).sum::<f64>() + uniform())
        .collect();

    let t = Instant::now();
    let mut b = GramBuilder::new(d);
    for (row, &yv) in flat.chunks_exact(d).zip(&targets) {
        b.add(row, yv)?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let lam = g.lambda_max(1.0)? * 1e-3f64.powf(60.0 / 99.0);
    let mut w = vec![0.0; d];
    let sweeps = elastic_net(&g, lam, 1.0, &mut w, Solver::default())?;
    let t_ours = t.elapsed().as_secs_f64();

    let xs = Array2::from_shape_fn((rows, d), |(i, j)| {
        (flat[i * d + j] - g.mean[j]) / g.scale[j]
    });
    let yc: Array1<f64> = targets.iter().map(|v| v - g.y_mean).collect();
    let data = Dataset::new(xs, yc);
    let t = Instant::now();
    let model = ElasticNet::params()
        .penalty(lam)
        .l1_ratio(1.0)
        .with_intercept(false)
        .fit(&data)?;
    let t_linfa = t.elapsed().as_secs_f64();
    let diff = model
        .hyperplane()
        .iter()
        .zip(&w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("\n1,000,000 x 10, lasso at lambda = {lam:.4}:");
    println!(
        "  regularize-rs, Gram pass + fit: {:.1} ms ({sweeps} sweeps)",
        t_ours * 1e3
    );
    println!(
        "  linfa-elasticnet, default tolerance: {:.1} ms ({} sweeps over the rows)",
        t_linfa * 1e3,
        model.n_steps()
    );
    println!("  max |linfa - regularize-rs| = {diff:.1e}");
    Ok(())
}
```

Output (the fourth of four runs):

```text
ridge       lambda = 1: max |linfa - regularize-rs| = 3.1e-13 (100000 sweeps)
elastic net lambda = 1: max |linfa - regularize-rs| = 6.4e-12 (31 sweeps)
lasso       lambda = 1: max |linfa - regularize-rs| = 3.1e-12 (44 sweeps)
ridge with default settings: 1000 sweeps (max_iterations defaults to 1,000), duality gap 8.5e5
with_intercept(true), uncentered features, lambda = 1e-6: training MSE 3205.1
with_intercept(true), centered   features, lambda = 1e-6: training MSE 2859.7

1,000,000 x 10, lasso at lambda = 0.0132:
  regularize-rs, Gram pass + fit: 55.7 ms (5 sweeps)
  linfa-elasticnet, default tolerance: 269.7 ms (3 sweeps over the rows)
  max |linfa - regularize-rs| = 3.2e-10
```

**Reading it.**

- **Same answers.** The two crates agree to 3.1 × 10⁻¹³ for ridge, 6.4 × 10⁻¹² for the elastic net and 3.1 × 10⁻¹² for the lasso, which confirms the shared objective scaling.
- **Ridge never stops early.** linfa-elasticnet 0.9.0 stops when a duality gap falls below the tolerance, and its gap formula relies on the L1 term. With `l1_ratio` = 0 the computed "gap" is the objective itself (8.5 × 10⁵ here), so pure ridge always runs all `max_iterations` sweeps: 100,000 in the first line, 1,000 with the defaults. The answer is still right, but for ridge a closed-form solve is the better tool.
- **Center your features.** With `with_intercept(true)`, the library subtracts the mean of y but fits X exactly as given, so the intercept is right only for centered features. On the raw diabetes features, nearly unpenalized, the training error is 3,205.1; centered first, it is 2,859.7, the least-squares value.
- **Speed.** On the million rows, linfa-elasticnet needs three sweeps over all the rows at its default tolerance (10⁻⁴), 270–309 ms across four runs, against 51–56 ms for the Gram pass plus fit; the two answers agree to 3.2 × 10⁻¹⁰.

### Performance, measured honestly

One thread on the same two-core Intel Xeon at 2.1 GHz, 1,000,000 rows × 10 features. Each time is the range over four runs of the program; the Rust programs time one call per run, and the Python timings, which come from `timings.py`, take the best of three calls per run, with BLAS limited to one thread.

| Task | Time |
| --- | --- |
| Rust, one pass to build the Gram matrix | 48.7–92.1 ms |
| Rust, lasso path, 100 values of λ, from the Gram matrix | 0.050–0.065 ms |
| Rust, ridge at the same 100 values | 0.038–0.056 ms |
| linfa-elasticnet, one lasso fit on standardized data | 270–309 ms |
| NumPy, standardize X and center y | 170–195 ms |
| NumPy, Gram matrix XᵀX/n and Xᵀy/n (BLAS) | 27.2–41.7 ms |
| scikit-learn `lasso_path`, 100 values, `precompute=True` (Gram included) | 130–163 ms |
| scikit-learn `lasso_path`, 100 values, `precompute=False` | 2,681–2,867 ms |
| scikit-learn `Ridge`, one fit (`solver="cholesky"`) | 101–128 ms |

**Reading it.** Once the Gram matrix exists, the whole path costs microseconds: 100 lasso fits in 0.050–0.065 ms, because each update touches 10 numbers instead of a million rows. Without the Gram matrix, scikit-learn's path takes 2.7–2.9 s, since every coordinate update passes over all the rows. NumPy builds the Gram matrix faster than the crate's plain loop (27–42 ms against 49–92 ms) because BLAS uses blocked, vectorized kernels (chapter [2.8](../../part-02-programming-and-tools/08-numerical-rust.md)). The crate's advantage is elsewhere: it streams rows, folds the standardization in, and never holds the 80 MB matrix that NumPy needs, plus 170–195 ms to standardize it. The Rust timing range is wide because the first two runs were slower (92.1 and 78.6 ms); the last two took 48.7 and 52.5 ms. For many features, the Gram matrix grows as p² and naive updates over the rows win; the scale layer returns to that choice.

## [L4] Theory and proofs

Ridge's bias and variance have closed forms, and they prove that a small enough penalty always beats least squares at estimating the weights. The lasso's guarantees take a different shape: bounds on prediction error that depend on the number of features only through log p, and conditions under which it finds exactly the right features. Throughout, y = Xw\* + ε with X fixed and centered, and the errors ε independent with mean 0 and variance σ².

### 1. Bias and variance of ridge

The ridge solution is linear in y, so its mean and covariance follow directly:

```math
\mathbb{E}[\hat{\mathbf{w}}_\lambda] = (X^\top X + n\lambda I)^{-1} X^\top X\, \mathbf{w}^*, \qquad \mathop{\mathrm{Cov}}(\hat{\mathbf{w}}_\lambda) = \sigma^2 (X^\top X + n\lambda I)^{-1} X^\top X\, (X^\top X + n\lambda I)^{-1}
```

In the coordinates of the singular vectors, with θ\_j = v\_jᵀw\* the true weight along direction j, the expected squared error splits into one bias and one variance term per direction:

```math
\mathbb{E}\,\lVert \hat{\mathbf{w}}_\lambda - \mathbf{w}^* \rVert^2 = \sum_{j=1}^{p} \frac{(n\lambda)^2\,\theta_j^2 + \sigma^2 d_j^2}{(d_j^2 + n\lambda)^2}
```

At λ = 0 this is σ²Σ 1/d\_j², the least-squares variance, which explodes when some d\_j is small. The derivative of each term at λ = 0 is −2nσ²/d\_j⁴ < 0: the variance falls at first order while the bias, which grows like λ², is still negligible. So whenever least squares exists, some λ > 0 has strictly smaller expected error. This is the existence result of Hoerl and Kennard (1970), and the reason ridge is not a hack.

Setting the derivative of one term to zero gives its best penalty, nλ = σ²/θ\_j², the same for every d\_j. If every θ\_j² equals some τ², the best penalty is λ = σ²/(nτ²): exactly the Bayesian ridge of the derivations layer. The prior that makes ridge the posterior mean is also the one that makes it optimal.

### 2. Effective degrees of freedom

For any fitting procedure, the degrees of freedom are df = (1/σ²) Σᵢ Cov(ŷᵢ, yᵢ): how strongly each fitted value follows its own observation. For a linear smoother ŷ = Hy, df = tr(H), which for ridge is the Σ d\_j²/(d\_j² + nλ) of the derivations layer. For the lasso, Zou, Hastie and Tibshirani (2007) proved a remarkable fact: the number of nonzero weights is an unbiased estimate of its degrees of freedom, with no special assumption on the features. Selection costs degrees of freedom, but shrinkage gives them back.

Degrees of freedom turn a training error into an estimate of test error without cross-validation:

```math
C_p(\lambda) = \frac{1}{n}\lVert \mathbf{y} - \hat{\mathbf{y}}_\lambda \rVert^2 + \frac{2\sigma^2}{n}\mathop{\mathrm{df}}(\lambda), \qquad \mathop{\mathrm{GCV}}(\lambda) = \frac{\tfrac{1}{n}\lVert \mathbf{y} - \hat{\mathbf{y}}_\lambda \rVert^2}{\big(1 - \mathop{\mathrm{df}}(\lambda)/n\big)^2}
```

C\_p needs an estimate of σ²; generalized cross-validation (Golub, Heath and Wahba, 1979) does not, and approximates leave-one-out error for ridge.

### 3. The lasso's prediction error: a short proof

Write δ = ŵ − w\* for the lasso's error. Because ŵ minimizes the objective, its value there is no larger than at w\*; expanding y = Xw\* + ε and cancelling gives the *basic inequality*:

```math
\frac{1}{2n}\lVert X\boldsymbol{\delta} \rVert^2 \;\le\; \frac{1}{n}\boldsymbol{\varepsilon}^\top X \boldsymbol{\delta} + \lambda\big(\lVert \mathbf{w}^* \rVert_1 - \lVert \hat{\mathbf{w}} \rVert_1\big) \;\le\; \Big\lVert \frac{X^\top \boldsymbol{\varepsilon}}{n} \Big\rVert_\infty \lVert \boldsymbol{\delta} \rVert_1 + \lambda\big(\lVert \mathbf{w}^* \rVert_1 - \lVert \hat{\mathbf{w}} \rVert_1\big)
```

The second step is Hölder's inequality. Now choose λ at least twice the largest noise correlation, ‖Xᵀε/n‖\_∞ ≤ λ/2. Using ‖δ‖₁ ≤ ‖ŵ‖₁ + ‖w\*‖₁, the right side is at most (λ/2)(‖ŵ‖₁ + ‖w\*‖₁) + λ‖w\*‖₁ − λ‖ŵ‖₁ ≤ (3λ/2)‖w\*‖₁, so

```math
\frac{1}{n}\lVert X(\hat{\mathbf{w}} - \mathbf{w}^*) \rVert^2 \;\le\; 3\lambda \lVert \mathbf{w}^* \rVert_1
```

How large must λ be? With Gaussian noise and standardized columns, each x\_jᵀε/n is normal with variance σ²/n, and a union bound over the p columns shows that λ = 2σ√(2 log(2p/η)/n) works with probability at least 1 − η. The prediction error is then of order ‖w\*‖₁ σ √(log p / n): the number of features enters only through log p, which is why the lasso can work with p far larger than n. This *slow rate* needs no assumption on X at all.

Under a *restricted eigenvalue* condition, which says XᵀX/n is well conditioned on the nearly sparse directions the error can take (Bickel, Ritov and Tsybakov, 2009), the *fast rate* holds: prediction error of order σ² s log p / n, where s is the number of nonzero true weights. Compare least squares on all p features, σ²p/n, and an oracle that knows the s right features, σ²s/n. Not knowing which features matter costs only the factor log p. Experiment 1 of the Python layer shows the gap in practice: 1.71 for the lasso, 1.12 for the oracle, 5.90 for least squares.

### 4. When the lasso finds the right features

Predicting well and selecting correctly are different goals. Let S be the set of features whose true weights are nonzero, and X\_S its columns. The lasso recovers exactly S, with high probability as n grows, essentially if and only if the *irrepresentable condition* holds (Zhao and Yu, 2006):

```math
\Big\lVert X_{S^c}^\top X_S \,\big(X_S^\top X_S\big)^{-1} \mathop{\mathrm{sign}}(\mathbf{w}^*_S) \Big\rVert_\infty \;\le\; 1 - \eta \quad \text{for some } \eta \gt 0
```

In words: no irrelevant feature can be well imitated by a combination of the relevant ones. A second requirement, the *beta-min* condition, asks that the true nonzero weights be large compared with λ, or the lasso cannot tell them from zero. Both fail easily with correlated features, and even when they hold, the λ that predicts best is smaller than the λ that selects exactly. That is why cross-validation keeps too many features: 38 for 10 true ones in Experiment 1. For selection, use a larger λ, refit and threshold, or stability selection.

### 5. Uniqueness and how many features the lasso can keep

When the columns of X are in *general position* (no small set of them is exactly linearly dependent), the lasso solution is unique and has at most min(n, p) nonzero weights (R. J. Tibshirani, 2013). With more features than examples, the lasso therefore keeps at most n of them; the elastic net has no such limit, one of Zou and Hastie's arguments for it. The solution path is piecewise linear in λ (Osborne, Presnell and Turlach, 2000), which is why least angle regression can compute the whole lasso path exactly, at about the cost of one least-squares fit (Efron and colleagues, 2004).

### 6. What cross-validation does and does not guarantee

Cross-validation estimates the test error of a whole procedure, fit and selection of λ included, not of the one model you finally keep. The minimum of a noisy curve is also biased low: among 100 values of λ, the luckiest one looks better than it is. Nested cross-validation removes that bias, as in the in-practice layer. The one-standard-error rule is a heuristic, not a theorem: it trades a little estimated accuracy for a simpler model, on the grounds that differences smaller than the noise in the estimate are not real.

## [L4] At scale and in production

The measurements in the Rust layer contain the main lesson: for regularized linear models, almost all the cost is one pass over the data. What you do after that pass, a path of 100 fits or 100 ridge solves, takes well under a millisecond when p is small. Scaling up is therefore about how you make that pass, and what to do when p is too large for a p × p matrix.

### Many rows, few features: sufficient statistics

Every fit in this chapter depends on the data only through n, the column sums, XᵀX and Xᵀy (and yᵀy for the objective). These are sums over rows, so they can be built in one streaming pass, in any order, on any number of machines: each worker accumulates its shard and the totals are added. The result is exact, not an approximation, and its size is p² numbers regardless of n. Three practical points:

- **Accumulate stably.** Raw sums of x² lose digits when a feature's mean is large compared with its spread. Accumulate deviations from a running mean (Welford's method, which merges across shards), or subtract a fixed shift such as the first row's values.
- **Cross-validate from the same statistics.** The Gram matrix of the training part of a fold is the full Gram matrix minus the held-out fold's. With K per-fold statistics, all K fits need no further pass over the data.
- **Precision.** XᵀX squares the condition number of X. For the diabetes data the singular values run from 42.2 to 1.95, so κ(X) ≈ 22 and κ(XᵀX) ≈ 470. Ridge solves (XᵀX + nλI)w = Xᵀy, whose condition number is (d₁² + nλ)/(d\_p² + nλ): at λ = 1 that is about (1,781 + 442)/(3.8 + 442) ≈ 5. Regularization is also a numerical cure.

### Many features: work with the rows

When p reaches tens of thousands, a p × p matrix no longer fits, and the solvers change strategy:

- **Naive updates.** Coordinate descent keeps the residual r = y − Xw and updates it after each coordinate change, costing O(n) per update, or O(nnz) per column for sparse data. This is what scikit-learn does with `precompute=False` and what linfa-elasticnet always does; it was the 2.7–2.9 s line in the timing table.
- **Warm starts and active sets.** Along a path, start each fit from the previous solution, and sweep mostly over the nonzero coordinates, with a full sweep to confirm. Most coordinates never move.
- **Screening.** The strong rules (Tibshirani and colleagues, 2012) discard, before fitting at the next λ, every feature whose correlation with the current residual is far below the threshold. They can be wrong, so they are followed by a check of the optimality conditions on the discarded features, which rarely finds a violation. Together these let glmnet-style solvers fit whole paths on very wide data at little more than the cost of one fit.
- **Sparse inputs.** Centering a sparse X makes it dense. Keep X sparse and subtract the means inside the computation: (x − μ)ᵀr = xᵀr − μ·Σr costs no more than xᵀr.

### Too many rows for a pass per sweep: stochastic methods

When even one pass is expensive, fit by stochastic gradient or proximal methods on mini-batches. For ridge this is simply SGD with an L2 term. For the lasso, a plain subgradient step never lands exactly on zero; the *proximal* step applies the soft threshold of the derivations layer after each gradient step (ISTA, or its accelerated form FISTA), and does produce exact zeros. In deep learning, an L2 penalty becomes *weight decay*, which needs care with adaptive optimizers (the frontier layer).

### In production

- **The model is more than the weights.** Ship the means and scales used to standardize, the intercept, the value of λ and how it was chosen, and the feature list. A `Pipeline` that holds the scaler and the model together is the simplest way to keep them in step.
- **Sparsity is an operational win.** A lasso that keeps 5 of 10 features, like the λ\_1se model, needs only 5 upstream data feeds, 5 sets of monitoring and 5 things that can break. On wide data the savings are much larger.
- **Selected sets are unstable.** With correlated features, retraining on new data can swap one feature for its near-twin with almost no change in accuracy. If people read the selected set as meaningful, use the elastic net, stability selection, or report selection frequencies across bootstrap samples.
- **Retrain the penalty too.** The best λ depends on n and on the noise level, so re-run cross-validation at each retrain rather than reusing an old λ. Monitor the number of selected features and the size of the coefficients alongside the error: a sudden change is often the first sign of a broken upstream feature.

## [L5] Architecture and trade-offs

A penalty is a statement about the world: ridge says many small effects, the lasso says few effects, the elastic net says few groups of related effects. The right choice is the one whose statement is closest to the truth, and you rarely know the truth. This layer collects what the chapter's experiments and the literature say about choosing.

### What the experiments showed

| Truth | Ridge | Lasso | Elastic net | Least squares (min-norm) |
| --- | --- | --- | --- | --- |
| 10 of 200 features matter (Experiment 1) | 5.78 | **1.71** | 2.41 | 5.90 |
| 2 groups of 5 strongly correlated features (Experiment 2) | 1.74 | **1.18**, 8 of 10 found | 1.19, **10 of 10 found** | 2.76 |
| All 200 features matter a little (Experiment 3) | **6.12** | 8.88 | 8.06 | 6.29 |
| Diabetes, 65 features (the 10 plus squares and products) | 3,008 | 3,014 | 3,010 | 3,635; **2,994** on the original 10 |

Median test MSE over 20 seeds for the simulations (noise variance 1, so 1.00 is the best possible); for diabetes, the nested cross-validation test MSE of the in-practice layer.

Four lessons:

- **Sparse truth: the lasso wins by a lot.** In Experiment 1 it cut the error of ridge by more than two thirds.
- **Dense truth: the lasso loses, and badly.** In Experiment 3 it barely beats predicting zero (8.88 against 9.04), while ridge matches the oracle. No method does well there, which is the *bet on sparsity* of Hastie, Tibshirani and Friedman: use a procedure that does well in sparse problems, since nothing does well in dense ones.
- **Correlated groups: the elastic net keeps the whole group.** Its error equals the lasso's, but it finds all 10 true features where the lasso, picking one of each near-identical set, finds 8.
- **Plenty of data and few features: penalties buy little.** With 442 patients and the 10 original features, least squares (2,994) is as good as any penalized model, and on those 10 features the lasso's best cross-validated error (2,981) is within noise of nearly no penalty (2,984). The payoff came when the feature set grew to 65: the penalized models stayed near 3,010 while least squares rose to 3,635.

### A decision table

| Situation | First choice | Why |
| --- | --- | --- |
| n ≫ p, features chosen with care | Least squares, or ridge with a small λ | Little variance to remove; ridge guards against collinearity |
| Many features, expect most to matter | Ridge | Matches a dense truth; closed form; every λ from one SVD |
| Many features, expect few to matter | Lasso, or relaxed lasso | Matches a sparse truth; cheaper model to run |
| Correlated groups of features | Elastic net | Keeps or drops a group together; stable selection |
| You need the selected set to mean something | Stability selection or elastic net, then refit | The lasso's choice among correlated features is close to arbitrary |
| Categorical features with many levels | Group lasso | Selects or drops all of a category's columns together |
| You need uncertainty, or have few rows | Bayesian ridge or Bayesian lasso | One fit, error bars, evidence-based λ |

### The neighbours

- **Variants of the lasso.** The *relaxed lasso* (Meinshausen, 2007) refits on the selected set with a weaker penalty, removing much of the lasso's shrinkage bias; in the large comparison of Hastie, Tibshirani and Tibshirani (2020) it was the best all-rounder. The *adaptive lasso* (Zou, 2006) weights each feature's penalty by an initial estimate, which can make selection consistent where the plain lasso is not. The *group lasso* (Yuan and Lin, 2006) penalizes the Euclidean norm of each group of weights.
- **Best subset selection** picks the best k features exactly. It is no longer hopeless at moderate p with mixed-integer optimization (Bertsimas, King and Mazumder, 2016), and it does better than the lasso when the signal-to-noise ratio is high, worse when it is low (Hastie, Tibshirani and Tibshirani, 2020).
- **Principal components regression** (chapter [12.11](../11-dimensionality-reduction/README.md)) keeps the top principal directions and drops the rest. Ridge does the same thing smoothly, shrinking direction j by d\_j²/(d\_j² + nλ): the low-variance directions are shrunk most, but none is thrown away.
- **Trees and boosting** (chapters [12.8](../08-decision-trees/README.md) and [12.9](../09-ensembles/README.md)) find nonlinear effects and interactions, and choose features as they split. On data with a roughly linear signal and few rows, a penalized linear model is often as accurate and far easier to explain; on large tabular data with interactions, boosting usually wins. Try both.
- **Other losses.** Every penalty here works with other losses: the lasso and ridge for logistic regression (chapter [12.3](../03-logistic-regression-and-glms/README.md)), and ridge as kernel ridge regression (chapter [12.7](../07-svms-and-kernel-methods/README.md)).

### Choosing λ: cross-validation or evidence?

On the 10 diabetes features, two principled methods chose ridge penalties seven times apart: evidence maximization λ = 0.0336, efficient leave-one-out λ = 0.0045. Neither is wrong, and with 442 patients and 10 features the choice matters little: the lasso's cross-validation curve was just as flat, 2,981 at its best against 2,984 with almost no penalty. Evidence maximization uses all the data in one fit and gives error bars, but trusts the Gaussian prior. Cross-validation trusts nothing but the data and costs K fits per λ. For prediction, cross-validation is the default; for small data or when you need uncertainty, the Bayesian route is attractive.

### Engineering choices

- **Training and serving are different problems.** Fitting needs a solver, cross-validation and a path; serving needs a dot product. Train in Python with scikit-learn or glmnet, then ship the weights, intercept and scaling to any language. A Rust service needs no ML library to serve a linear model.
- **Library or your own solver?** Use a library. Write your own, as in the Rust layer, when the data pass itself is the bottleneck (streaming, shards, a database) or when you need a Gram-matrix path that the library lacks. Check any library against a reference, as the Rust layer did: linfa-elasticnet's answers are right, but its ridge never stops early and its intercept assumes centered features.

## [L6] Frontier

Ridge and the lasso are fifty and thirty years old, yet they sit at the center of several active questions: why huge models that fit their training data exactly still generalize, how optimizers regularize without a penalty, how to do honest inference after selecting features, and how sparsity helps us read neural networks.

### Interpolation without a penalty

Classical advice says never fit the training data exactly when p > n. Yet the minimum-norm least-squares solution, which does exactly that, did surprisingly well in this chapter's simulations: 5.90 against ridge's 5.78 in Experiment 1, and 6.29 against 6.12 in Experiment 3, the same as the oracle. Hastie, Montanari, Rosset and Tibshirani (2022) analyse this "ridgeless" interpolation and show that its risk blows up as p/n approaches 1 and falls again beyond it, the *double descent* curve that chapter [12.5](../05-statistical-learning-theory/README.md) studies. Kobak, Lomond and Sanchez (2020) showed that on real high-dimensional data the best ridge penalty can be zero or even negative: many small, noisy features act together as an implicit ridge penalty, so an explicit one is no longer needed. The lesson for practice is not to stop regularizing, but that "no explicit penalty" is not the same as "no regularization".

### Implicit regularization by the optimizer

Gradient descent on least squares started from zero stays in the row space of X, so in the p > n case it converges to the minimum-norm solution: the optimizer chooses among the many exact fits, which is a form of regularization. Stopping early does more. Ali, Kolter and Tibshirani (2019) compared gradient flow at time t with ridge at λ = 1/t and proved that its risk is never more than 1.69 times the ridge risk, all along the path. Early stopping, the most common regularizer in deep learning, is close to ridge in disguise.

### Weight decay is not always an L2 penalty

For plain SGD, adding (λ/2)‖w‖² to the loss and shrinking the weights by a fixed factor each step (*weight decay*) are the same thing, up to a rescaling by the learning rate. For adaptive optimizers such as Adam they are not: the L2 gradient is divided by the per-coordinate step sizes, so weights with large gradients are barely penalized. Loshchilov and Hutter (2019) proposed decoupling the decay from the gradient step, the optimizer now widely known as AdamW. The deep learning parts of this guide return to it; the point here is that the Bayesian reading of a penalty assumes it enters the objective, not the optimizer.

### Inference after selection

The lasso picks features using the same data you would use to test them, so the usual p-values and confidence intervals for the selected weights are too optimistic. Three lines of work address this:

- **Selective inference** conditions on the event that the lasso chose this set and derives exact intervals given that event (Lee, Sun, Sun and Taylor, 2016).
- **The debiased lasso** adds a one-step correction to the lasso estimate that removes the shrinkage bias to first order and gives approximately normal estimates, with intervals even when p > n (surveyed in chapter 6 of Hastie, Tibshirani and Wainwright, 2015).
- **Stability selection** (Meinshausen and Bühlmann, 2010) refits on many half-samples and keeps the features selected in a large share of them, with a bound on the expected number of false selections.

The simplest honest approach remains sample splitting: select on one half, test on the other.

### Beyond convex penalties

The lasso shrinks large weights as much as small ones, which biases them. Nonconvex penalties such as SCAD (Fan and Li, 2001) flatten out for large weights, keeping selection while removing that bias, at the price of local minima. At the far end, best subset selection with an L0 constraint, long dismissed as intractable beyond about 30 features, is now solved to provable optimality for hundreds of features, and nearly so for thousands, by mixed-integer optimization (Bertsimas, King and Mazumder, 2016). Comparisons such as Hastie, Tibshirani and Tibshirani (2020) show that no single penalty dominates: the signal-to-noise ratio decides.

### Sparsity for reading neural networks

The L1 penalty has found a new use in interpretability research. A *sparse autoencoder* rewrites a network's internal activations as a combination of many more candidate features than the network has neurons, trained to minimize reconstruction error plus an L1 penalty on the feature activations, so each activation is explained by only a few features. Anthropic used this to extract interpretable features from a one-layer transformer (Bricken and colleagues, 2023) and then from the production model Claude 3 Sonnet (Templeton and colleagues, 2024). It is the lasso's idea, few active causes, applied to the inside of a model instead of its inputs.

## Summary

Regularization adds a penalty on the size of the weights to the least-squares loss, trading a little bias for a large cut in variance. Ridge shrinks every weight smoothly, the lasso shrinks and sets some weights exactly to zero, and the elastic net mixes the two. Each penalty is a prior in disguise, the strength λ is chosen by cross-validation, and the features must be standardized for the penalty to be fair.

### Key results

- Ridge has the closed form (XᵀX + nλI)⁻¹Xᵀy; it exists even when p > n, and it shrinks the j-th principal direction by the factor d\_j²/(d\_j² + nλ).
- The lasso has no closed form, but each coordinate does: soft-thresholding. Cyclic coordinate descent with warm starts along a path of λ is the standard algorithm.
- Above λ\_max = max\_j |x\_jᵀy|/(nα) every weight is zero; below it, features enter the model one at a time.
- The lasso's corners make exact zeros likely; ridge's round constraint makes them almost impossible. With correlated features the lasso picks one, the elastic net keeps the group.
- Ridge is the posterior mode and mean under a Gaussian prior (λ = σ²/(nτ²)); the lasso is the posterior mode under a Laplace prior (λ = σ²/(nb)).
- Some λ > 0 always gives ridge a smaller expected error than least squares. Ridge's degrees of freedom are Σ d\_j²/(d\_j² + nλ); for the lasso, the number of nonzero weights is an unbiased estimate.
- With λ of order σ√(log p / n), the lasso's prediction error grows only with log p, which is why it works with p ≫ n; finding exactly the right features needs much stronger conditions.
- Choose λ by K-fold cross-validation; the one-standard-error rule picks a simpler model at almost the same error; estimate the final error by nested cross-validation.
- At scale, one pass builds the Gram matrix and every fit after it costs microseconds; with very many features, use naive updates, screening rules and sparse data.

### Formula sheet

```math
\begin{aligned}
&\text{Objective:} && \tfrac{1}{2n}\lVert \mathbf{y} - X\mathbf{w} \rVert^2 + \lambda\Big(\alpha \lVert \mathbf{w} \rVert_1 + \tfrac{1-\alpha}{2}\lVert \mathbf{w} \rVert_2^2\Big) \quad (\alpha = 0 \text{ ridge},\ \alpha = 1 \text{ lasso}) \\
&\text{Ridge:} && \hat{\mathbf{w}}_\lambda = (X^\top X + n\lambda I)^{-1} X^\top \mathbf{y} = \sum_j \frac{d_j}{d_j^2 + n\lambda}\,(\mathbf{u}_j^\top \mathbf{y})\, \mathbf{v}_j \\
&\text{Soft threshold:} && S(z, t) = \mathop{\mathrm{sign}}(z)\max(|z| - t,\, 0) \\
&\text{Coordinate update:} && w_j \leftarrow \frac{S\big(\tfrac{1}{n}\mathbf{x}_j^\top \mathbf{r}^{(j)},\ \lambda\alpha\big)}{\tfrac{1}{n}\mathbf{x}_j^\top \mathbf{x}_j + \lambda(1-\alpha)} \\
&\text{Entry point:} && \lambda_{\max} = \max_j \lvert \mathbf{x}_j^\top \mathbf{y} \rvert / (n\alpha) \\
&\text{Degrees of freedom:} && \mathop{\mathrm{df}}_{\text{ridge}}(\lambda) = \sum_j \frac{d_j^2}{d_j^2 + n\lambda}, \qquad \widehat{\mathop{\mathrm{df}}}_{\text{lasso}} = \#\{j : \hat{w}_j \neq 0\} \\
&\text{Priors:} && w_j \sim \mathcal{N}(0, \tau^2) \Rightarrow \lambda = \frac{\sigma^2}{n\tau^2}, \qquad w_j \sim \text{Laplace}(0, b) \Rightarrow \lambda = \frac{\sigma^2}{nb} \\
&\text{Library scaling:} && \texttt{Ridge(alpha)} = n\lambda, \quad \texttt{Lasso(alpha)} = \lambda, \quad \texttt{ElasticNet(alpha, l1\_ratio)} = (\lambda, \alpha)
\end{aligned}
```

### Glossary

| Term | Meaning |
| --- | --- |
| Regularization | Adding a penalty (or another constraint) to the loss so the model prefers simpler solutions |
| Ridge (L2) | The penalty λ‖w‖²/2: shrinks all weights, sets none to zero |
| Lasso (L1) | The penalty λ‖w‖₁: shrinks weights and sets some exactly to zero |
| Elastic net | A mix of the L1 and L2 penalties, with mixing weight α |
| Shrinkage | Pulling estimates toward zero, which adds bias and removes variance |
| Soft-thresholding | Moving a number toward zero by a fixed amount and stopping at zero |
| Regularization path | The fitted weights as a function of λ, from λ\_max down |
| Warm start | Starting the fit at one λ from the solution at the previous λ |
| Effective degrees of freedom | How strongly the fitted values follow the data; between 0 and p for ridge |
| One-standard-error rule | Choosing the largest λ whose cross-validated error is within one standard error of the minimum |
| Nested cross-validation | An outer loop that estimates the error of the whole procedure, tuning included, in an inner loop |
| Irrepresentable condition | The condition under which the lasso can find exactly the true features |
| Weight decay | Shrinking the weights by a fixed factor each step; the same as an L2 penalty for SGD, not for Adam |

### Cheat sheet

| Question | Default answer |
| --- | --- |
| Which tool? | scikit-learn `RidgeCV`, `LassoCV`, `ElasticNetCV` inside a `Pipeline` with `StandardScaler`; glmnet in R |
| Which penalty? | Ridge if most features should matter, the lasso if few, the elastic net if features come in correlated groups |
| How to choose λ? | K-fold cross-validation over a log grid from λ\_max; the one-standard-error rule for a simpler model |
| What to do every time? | Standardize inside the pipeline, never penalize the intercept, report nested-CV error |
| Red flags? | Selected features change from fold to fold; λ at the edge of the grid; a lasso coefficient read as a causal effect |
| Need the selection to mean something? | Refit, use stability selection, or split the sample: select on one half, test on the other |
| More features than examples? | Ridge or the lasso; plain least squares interpolates the noise |
| The data does not fit in memory? | Accumulate the Gram matrix in one pass, or use proximal SGD |

## Exercises

Eighteen exercises, two to four per level. Do the ones at your level and one level above; answer sketches for selected exercises follow the list.

**L1: concepts**

1. Explain why adding a penalty raises the training error but can lower the test error. Use the words bias and variance.
2. A colleague fits a lasso to predict spending from income (in dollars, spread of tens of thousands) and age (in years, spread of about 15), without scaling. Which feature does the penalty hit harder in effect, and what should they do?
3. The lasso on the diabetes data keeps `s1` and drops `s2`, which correlate at 0.90. Does this show that `s2` has no effect on disease progression?

**L2: computing**

4. For the five students of the worked example, compute the ridge line at λ = 1 and the lasso line at λ = 0.6 (penalty on the slope only, x centered but not scaled).
5. Compute S(z, 1) for z = 3, −0.5 and −2.
6. Change `regularization.py` to use 5 folds instead of 10. Do λ\_min and λ\_1se change, and does the one-standard-error model keep the same five features?

**L3: deriving**

7. Derive the lasso solution for one standardized feature from the subgradient condition, and show that it is soft-thresholding.
8. Show that ridge regression is least squares on augmented data: append the rows √(nλ)·I to X and p zeros to y.
9. Show from the optimality conditions that w = 0 is the elastic-net solution exactly when λ ≥ max\_j |x\_jᵀy|/(nα).
10. Show that the elastic net is a lasso on augmented data, and use this to explain why it can select more than n features.

**L4: proving**

11. Prove that if XᵀX = nI, the lasso solution is ŵ\_j = S(ŵ\_j^LS, λ), where ŵ^LS is the least-squares solution.
12. Prove that the derivative of ridge's expected squared error at λ = 0 is negative whenever X has full column rank and σ² > 0.
13. Show that with two identical columns the lasso solution is not unique, describe the whole set of solutions, and show that the elastic net with α < 1 picks the one that splits the weight equally.

**L5: designing**

14. A hospital has 500 patients and 2,000 measurements per patient and wants a short list of predictors that doctors can check. Design the analysis: penalty, choice of λ, how to report how stable the list is, and how to estimate the error honestly.
15. A warehouse table has 10 billion rows and 200 features. Design a lasso path with 10-fold cross-validation that reads the data as few times as possible.

**L6: researching**

16. Reproduce double descent: with n = 100 and p from 10 to 400 (sparse or dense truth), plot the test error of minimum-norm least squares and of cross-validated ridge. Compare with Hastie, Montanari, Rosset and Tibshirani (2022).
17. Train a linear model with Adam plus an L2 penalty and with AdamW, on features whose scales differ by a factor of 1,000. Which weights does each shrink, and why?
18. Rerun Experiment 1 of `sparse_recovery.py` at three signal-to-noise ratios, adding best subset (small p) or the relaxed lasso. Does the ranking change the way Hastie, Tibshirani and Tibshirani (2020) predict?

### Answer sketches

**2.** Age. An effect of similar size needs a tiny weight per dollar but a large weight per year, and the penalty charges by weight size, so age is penalized far more and may be dropped while income survives. Standardize the features (inside the pipeline) so the penalty treats them alike.

**3.** No. With two near-duplicate features the lasso keeps whichever fits marginally better and drops the other; most of `s2`'s information is carried by `s1`. Least squares gives them large weights of opposite sign (−37.68 and 22.68). Drop `s1` and `s2` will likely enter. And no regression weight is a causal effect without further assumptions.

**4.** x̄ = 3, ȳ = 4, S\_xx = 10, S\_xy = 6. Ridge slope 6/(10 + 5·1) = 0.4, intercept 4 − 0.4·3 = 2.8: ŷ = 2.8 + 0.4x. Lasso slope max(1.2 − 0.6, 0)/2 = 0.3, intercept 4 − 0.9 = 3.1: ŷ = 3.1 + 0.3x. Ridge at λ = 1 gives the same line as the lasso at λ = 0.4 in the worked example, and the lasso at λ = 0.6 the same as ridge at λ = 2: with one feature, different penalties can produce the same fit.

**5.** 2, 0 and −1.

**8.** ‖\[y; 0\] − \[X; √(nλ)I\]w‖² = ‖y − Xw‖² + nλ‖w‖², which is 2n times the ridge objective. Any least-squares solver (QR included) therefore solves ridge, and the augmented matrix always has full column rank when λ > 0.

**11.** With XᵀX = nI, the loss is constant − wᵀ(Xᵀy/n) + ‖w‖²/2, and Xᵀy/n = ŵ^LS. The objective splits into p problems ½w\_j² − w\_jŵ\_j^LS + λ|w\_j|, each solved by S(ŵ\_j^LS, λ).

**13.** If x₁ = x₂, the fit depends only on w₁ + w₂ = c, and |w₁| + |w₂| = |c| whenever both have the sign of c, so every such split is optimal: a whole segment of solutions. The elastic net adds (1 − α)λ(w₁² + w₂²)/2, which for fixed w₁ + w₂ is smallest at w₁ = w₂ = c/2. The objective is now strictly convex, so the solution is unique.

**15.** One pass: for each of the 10 folds accumulate n, the column sums, XᵀX, Xᵀy and yᵀy (about 40,000 numbers per fold), on as many workers as you like, and add the partial results. The training statistics for fold k are the totals minus fold k's. Every fit of the 10 paths and the final path then runs from 200 × 200 matrices in memory, in milliseconds.

## Interview questions

Typical questions at each level, with the core of a strong answer. Interviewers usually care less about the formulas than about whether you know what each penalty assumes and when it misleads.

### L2: junior

**What is the difference between ridge and the lasso?** Both add a penalty on the weights to the squared error. Ridge penalizes the sum of squares, which shrinks all weights but sets none to zero; the lasso penalizes the sum of absolute values, which sets some weights exactly to zero and so selects features. Ridge suits many small effects, the lasso a few large ones.

**Why must you standardize features before regularizing?** The penalty charges by the size of each weight, and a weight's size depends on its feature's units. Without scaling, a feature measured in small units is penalized more than one in large units for no reason. Fit the scaler inside the pipeline, on training data only, and do not penalize the intercept.

**How do you choose λ?** By K-fold cross-validation over a grid of values on a log scale, starting at the smallest λ that sets every weight to zero. Take the minimum, or the largest λ within one standard error of it for a simpler model. Then report the test error on data the tuning never saw.

### L3: mid-level

**Why does the lasso give exact zeros and ridge does not?** Geometrically, the L1 constraint region is a diamond with corners on the axes, and the error contours usually first touch it at a corner. Algebraically, the lasso's one-coordinate solution is soft-thresholding, which returns exactly zero whenever the correlation with the residual is below λ; ridge's is a division by (1 + λ), which never gives zero.

**Two features correlate at 0.95. What do ridge, the lasso and the elastic net do with them?** Ridge splits the weight roughly evenly between them. The lasso tends to keep one and drop the other, and which one can change from sample to sample. The elastic net keeps both with similar weights, the grouping effect. If the selected set must be stable, the lasso alone is the wrong tool.

**Your lasso keeps 38 features, but you believe about 10 matter. Why, and what do you do?** The λ that predicts best is smaller than the λ that selects exactly: extra features with small weights cost little in prediction. Use the one-standard-error rule, the relaxed lasso, stability selection, or a larger λ chosen for selection, and check the result on held-out data.

**How do you read the coefficients of a regularized model?** As shrunken, biased estimates in standardized units unless transformed back. A zero means "not needed given the others at this λ", not "no effect". Standard p-values do not apply after selection.

### L4: senior

**Show that ridge is a Bayesian estimate.** With Gaussian noise of variance σ² and independent N(0, τ²) priors on the weights, the negative log-posterior is the ridge objective with λ = σ²/(nτ²), so ridge is the posterior mode, and here also the mean. A Laplace prior gives the lasso as the mode; the posterior mean under that prior is not sparse.

**When can the lasso work with more features than examples?** For prediction, with λ of order σ√(log p / n) its error grows only with log p, and under a restricted-eigenvalue condition it is of order s log p / n for s true features. Exact recovery of the true features needs the irrepresentable condition and true weights well above the noise level, and is much harder.

**How is the lasso solved, and why is it fast?** Cyclic coordinate descent: each update is a soft-threshold of a partial residual correlation. Warm starts along a decreasing λ path, active sets and screening rules mean most coordinates are rarely touched. With few features, precompute the Gram matrix and each update costs O(p) instead of O(n).

### L5: staff and architect

**Design a system to fit and serve regularized models on billions of rows.** Compute the sufficient statistics (counts, sums, XᵀX, Xᵀy, yᵀy) per fold in one distributed pass, merge them, and fit every path and cross-validation fold in memory. For very wide data use naive coordinate descent with screening, or proximal SGD. Serve the weights, intercept and scaling as a dot product in any language, version them with the chosen λ, and monitor coefficient sizes, the selected set and the error.

**A product team wants a model whose features they can trust. Lasso, elastic net or something else?** Ask what "trust" means. For prediction with a short feature list, a cross-validated lasso or relaxed lasso. For a list that stays the same when the data changes, the elastic net or stability selection. For statements about effects, regularization alone cannot deliver: that needs selective inference or sample splitting, and for causal claims a design (chapter [12.16](../16-causal-inference/README.md)).

**When would you not regularize a linear model?** When n is much larger than p and the features are well chosen, as with the 10 diabetes features, where least squares matched every penalty; when you need unbiased coefficients with classical standard errors; or when a different model family is the real fix, such as trees for strong interactions.

## Further reading

One recommendation per need, ordered by level. The papers behind the theory and frontier layers are named where they are used.

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James, Witten, Hastie, Tibshirani and Taylor, [*An Introduction to Statistical Learning, with Applications in Python*](https://statlearning.com), chapter 6 | Ridge, the lasso and choosing λ, gently, with Python labs; free PDF from the authors |
| L2–L3 | Hastie, Qian and Tay, [*An Introduction to glmnet*](https://glmnet.stanford.edu/articles/glmnet.html) | The reference implementation's own guide: objective scaling, paths, cross-validation and λ\_1se |
| L3 | Murphy, [*Probabilistic Machine Learning: An Introduction*](https://probml.github.io/pml-book/book1.html), chapter 11 | Ridge and the lasso alongside their Bayesian readings, with Python code |
| L3–L4 | Hastie, Tibshirani and Friedman, [*The Elements of Statistical Learning*](https://web.stanford.edu/~hastie/ElemStatLearn/), chapter 3 | Shrinkage methods, the SVD view of ridge, and the comparison with subset selection and principal components; free PDF |
| L4 | Hastie, Tibshirani and Wainwright, [*Statistical Learning with Sparsity*](https://web.stanford.edu/~hastie/StatLearnSparsity_files/SLS_corrected_7.28.16.pdf) | The lasso and its relatives in depth: algorithms, theory and inference after selection; free PDF |
| L4 | Friedman, Hastie and Tibshirani, ["Regularization paths for generalized linear models via coordinate descent"](https://www.jstatsoft.org/v33/i01) (2010) | The algorithm this chapter implements, with warm starts and covariance updates |
| L4–L5 | Tibshirani (1996), "Regression shrinkage and selection via the lasso", and Zou and Hastie (2005), "Regularization and variable selection via the elastic net" | The two founding papers, still readable and full of insight |
| L5 | Hastie, Tibshirani and Tibshirani (2020), "Best subset, forward stepwise or lasso?" | A large, careful comparison of selection methods, and when each wins |
| L6 | The papers named in the Frontier layer | Interpolation and double descent, implicit regularization, decoupled weight decay, selective inference, sparse autoencoders |

**Companion code.** Every listing in this chapter, plus the simulations and timing scripts behind its numbers, is in the chapter's [code bundle](code/): a `python/` folder and two Rust crates (`regularize-rs`, dependency-free, and `regularize-ext` for the linfa-elasticnet comparison).

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.1 Linear regression](../01-linear-regression/README.md) · [12.3 Logistic regression and GLMs →](../03-logistic-regression-and-glms/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
