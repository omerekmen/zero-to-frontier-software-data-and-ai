# 12.3 Logistic regression and GLMs

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.2 Regularization](../02-regularization/README.md) · [12.4 Evaluation and metrics →](../04-evaluation-and-metrics/README.md) · [Code](code/)

Linear regression predicts a number. Many questions instead ask for a probability: will this patient's tumour turn out malignant, will this customer churn, which of ten digits is this? Logistic regression answers them with the same weighted sum of features, passed through a function that turns any number into a probability, and fitted by maximum likelihood instead of least squares. The same recipe, a linear predictor, a link function and a distribution for the target, gives the whole family of generalized linear models, including Poisson regression for counts.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain what a predicted probability and an odds ratio mean, and when a yes/no model is the right tool |
| L2 | Formal setup, worked example, Python | Fit and read a logistic regression, a softmax regression and a Poisson regression, and check them against two libraries |
| L3 | Derivations, in practice, Rust | Derive the gradient and Hessian, explain IRLS and the GLM family, choose thresholds from costs, check calibration, spot separation and overdispersion |
| L4 | Theory and proofs, at scale | Prove when the maximum-likelihood estimate exists, build Wald intervals, explain proper scoring rules, and fit on data that does not fit in memory |
| L5 | Architecture and trade-offs | Choose between logistic regression and other classifiers, and pick a GLM family and link for a new target |
| L6 | Frontier | Connect the softmax layer of a neural network, temperature scaling and implicit bias to what this chapter derives |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.1 Linear regression](../01-linear-regression/README.md) | Everything: the linear predictor, normal equations, gradient descent | L2 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) and [1.8 Statistics](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Likelihood, Bernoulli and Poisson distributions, standard errors | L2 |
| [2.3 NumPy and vectorization](../../part-02-programming-and-tools/03-numpy-and-vectorization.md) | Python | L2 |
| [1.4 Calculus](../../part-01-mathematical-foundations/04-calculus.md) and [1.5 Matrix calculus](../../part-01-mathematical-foundations/05-matrix-calculus.md) | Derivations | L3 |
| [1.9 Optimization](../../part-01-mathematical-foundations/09-optimization.md) | Newton's method, convexity | L3 |
| [12.2 Regularization](../02-regularization/README.md) | Penalties, separation, choosing α | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

## [L1] The big idea

A doctor looks at a breast tumour under a microscope and measures its cells. Is it malignant? The honest answer is rarely yes or no; it is a probability, such as 0.03 or 0.96. Logistic regression is the standard way to turn measurements into such a probability.

**From a score to a probability.** Start exactly as in linear regression: add up the features, each multiplied by a weight, plus an intercept. That gives a score that can be any number, from very negative to very positive. Then pass the score through the *sigmoid*, an S-shaped curve that squeezes any number into the range from 0 to 1. A score of 0 becomes 0.5; large positive scores approach 1, large negative scores approach 0.

**Odds, the natural unit.** The *odds* of an event are its probability divided by the probability that it does not happen: a probability of 0.8 is odds of 4 (to 1). The score of a logistic regression is the logarithm of the odds. So each weight has a direct reading: increasing a feature by one unit multiplies the odds by e^weight, the *odds ratio*. In the chapter's breast-cancer model, one standard deviation more of a feature called concave points multiplies the odds of malignancy by about 50.

**Fitting by likelihood, not least squares.** The weights are chosen to make the observed outcomes as probable as possible: a tumour that turned out malignant should have been given a high probability, a benign one a low probability. The penalty for a confident wrong answer is severe: predicting 0.01 for a tumour that is malignant costs far more than predicting 0.4. This penalty, the *log loss* or *cross-entropy*, is the same one that trains the output layer of almost every neural network classifier.

**More than two classes.** For ten handwritten digits, give each class its own weighted sum and turn the ten scores into ten probabilities that add up to 1 with the *softmax* function. That is multiclass (softmax) logistic regression.

**One family.** Linear regression, logistic regression and Poisson regression for counts (visits to a doctor, claims, clicks) are all *generalized linear models*: a weighted sum, a link function that maps the average outcome to that sum, and a distribution for the outcome. One algorithm fits them all.

**When it fits.** Use logistic regression when you need probabilities you can trust, weights you can explain, and a fast, robust baseline. It draws a straight boundary between the classes in the space of its features, so it misses interactions and curved boundaries unless you add them as features; trees and neural networks (chapters [12.8](../08-decision-trees/README.md) and [12.9](../09-ensembles/README.md), and Part XIII) find those on their own.

**One warning.** An odds ratio is an association, not a cause. Concave points do not cause cancer; they are a sign of it. Causal questions need the methods of chapter [12.16](../16-causal-inference/README.md).

## [L2] Formal setup

We have n examples (xᵢ, yᵢ) with yᵢ ∈ {0, 1}. As in chapter [12.1](../01-linear-regression/README.md), the design matrix X has one row per example and a leading column of ones for the intercept, so the linear predictor (the score) of example i is ηᵢ = xᵢᵀw.

**Model.** The probability of a 1 is the sigmoid of the score:

```math
p_i = P(y_i = 1 \mid \mathbf{x}_i) = \sigma(\eta_i) = \frac{1}{1 + e^{-\eta_i}}, \qquad \mathop{\mathrm{logit}}(p_i) = \log\frac{p_i}{1 - p_i} = \mathbf{x}_i^\top \mathbf{w}
```

The logit, the logarithm of the odds, is linear in the features; that is the whole model. Two facts about σ do most of the work later: σ(−z) = 1 − σ(z), and σ′(z) = σ(z)(1 − σ(z)), which is at most 1/4.

**Loss.** Each yᵢ is a Bernoulli outcome with probability pᵢ, so the likelihood is ∏ pᵢ^yᵢ (1 − pᵢ)^(1−yᵢ). Maximizing it is minimizing the negative log-likelihood, the *log loss* or *binary cross-entropy*:

```math
L(\mathbf{w}) = -\sum_{i=1}^{n} \Big[\, y_i \log p_i + (1 - y_i)\log(1 - p_i) \,\Big] = \sum_{i=1}^{n} \Big[ \log\big(1 + e^{\eta_i}\big) - y_i\,\eta_i \Big]
```

**Solution.** There is no closed form. Setting the gradient to zero gives the *score equations*, solved by Newton's method (derived in the derivations layer):

```math
\nabla L(\mathbf{w}) = X^\top(\mathbf{p} - \mathbf{y}) = \mathbf{0}, \qquad \nabla^2 L(\mathbf{w}) = X^\top S X, \quad S = \mathop{\mathrm{diag}}\big(p_i(1 - p_i)\big)
```

The first equation has a useful consequence: because X has a column of ones, the fitted probabilities add up to the number of 1s. A logistic regression with an intercept is always right on average over its training data.

**Decisions.** A probability becomes a decision by a threshold t: predict 1 when p ≥ t. The threshold 0.5 minimizes the number of errors; when a missed positive costs c\_FN and a false alarm costs c\_FP, the threshold that minimizes expected cost is t = c\_FP / (c\_FP + c\_FN).

**Several classes.** With K classes, each class k has its own weight vector w\_k, and the *softmax* turns the K scores into probabilities that add up to 1. The loss is the multiclass cross-entropy:

```math
p_{ik} = \frac{e^{\mathbf{x}_i^\top \mathbf{w}_k}}{\sum_{j=1}^{K} e^{\mathbf{x}_i^\top \mathbf{w}_j}}, \qquad L(W) = -\sum_{i=1}^{n}\sum_{k=1}^{K} y_{ik} \log p_{ik} \quad (y_{ik} = 1 \text{ if example } i \text{ is in class } k)
```

Adding the same vector to every w\_k leaves all the probabilities unchanged, so one class is redundant. Statistics packages fix one class as the baseline; machine-learning libraries keep all K and let a penalty pick the solution whose weights sum to zero. With K = 2, softmax is exactly the sigmoid.

**Generalized linear models.** A GLM has three parts: a distribution for y from the exponential family, the linear predictor η = xᵀw, and a *link function* g with g(μ) = η, where μ is the mean of y. Each family has a *canonical link*, the one that makes the algebra of the derivations layer come out as cleanly as it does for logistic regression.

| Family | Typical target | Variance V(μ) | Canonical link | Mean from η |
| --- | --- | --- | --- | --- |
| Gaussian | Amounts, measurements | σ² (constant) | identity | μ = η |
| Bernoulli (binomial) | Yes/no, proportions | μ(1 − μ) | logit | μ = σ(η) |
| Poisson | Counts | μ | log | μ = e^η |
| Gamma | Positive, skewed amounts | φμ² | inverse (log is common) | μ = 1/η |

A Poisson model of a count observed over an exposure tᵢ (a person-year, a number of policies) adds log tᵢ to ηᵢ as an *offset*, a term with its weight fixed at 1, so that the model is really one for the rate μᵢ / tᵢ.

**Regularization.** Everything in chapter [12.2](../02-regularization/README.md) carries over: add α/2 ‖w‖² (the intercept excluded) or an L1 term to the loss. The penalty also keeps the weights finite when the classes can be separated.

**Notation**

| Symbol | Meaning |
| --- | --- |
| n, p | Number of examples, number of features |
| xᵢ, yᵢ | Features of example i (with a leading 1), its outcome |
| w | Weights, the intercept w₀ first |
| ηᵢ = xᵢᵀw | Linear predictor (score, logit) |
| pᵢ, μᵢ | Predicted probability, predicted mean |
| σ, g | Sigmoid, link function |
| S, W | Diagonal matrix of pᵢ(1 − pᵢ), or of the IRLS weights in general |
| K | Number of classes |
| α | Penalty strength |

**Library naming.** The libraries in this chapter name the same choices differently, and their defaults differ in a way that matters: scikit-learn regularizes by default, statsmodels does not.

| Concept | This chapter | scikit-learn 1.10 | statsmodels 0.15 | linfa-logistic 0.9 |
| --- | --- | --- | --- | --- |
| Binary model | logistic regression | `LogisticRegression` | `Logit`, or `GLM` with `Binomial()` | `LogisticRegression` |
| Penalty strength | α in L(w) + α/2 ‖w‖² | `alpha`, same minimizer (`C = 1/alpha` deprecated in 1.10) | none (`fit_regularized` for penalties) | `alpha`, same scaling |
| Default penalty | — | `alpha=1.0` | none | `alpha` 1.0 |
| No penalty | α = 0 | `alpha=0.0` | the default | `.alpha(0.0)` |
| Solver | Newton (IRLS) | `solver="auto"`: L-BFGS for L2 | Newton (`Logit`), IRLS (`GLM`) | L-BFGS |
| Several classes | softmax | automatic for K ≥ 3 | `MNLogit` (baseline class) | `MultiLogisticRegression` |
| Counts | Poisson GLM | `PoissonRegressor` (`alpha=1` by default) | `GLM` with `Poisson()` | — |

scikit-learn writes its objective as the mean log loss plus (α/n) times the penalty, which is this chapter's L(w) + α/2 ‖w‖² divided by n: the same minimizer, so the same α means the same model in all three libraries.

## [L2] Worked example by hand

Twenty students took an exam. Ten went to an optional revision session and ten did not.

|  | Passed | Failed | Total |
| --- | --- | --- | --- |
| Attended (x = 1) | 8 | 2 | 10 |
| Did not attend (x = 0) | 4 | 6 | 10 |

We fit P(pass) = σ(w₀ + w₁x).

**Step 1: the answer in closed form.** With a single 0/1 feature, the model has exactly two probabilities to fit, one per group, and maximum likelihood sets each to its group's pass rate. The odds of passing are 8/2 = 4 for those who attended and 4/6 ≈ 0.667 for those who did not. So the intercept is the log-odds of the x = 0 group, w₀ = log(4/6) = −0.4055, and the slope is the log of the *odds ratio*, w₁ = log(4 / 0.667) = log 6 = 1.7918. Attending is associated with six times the odds of passing.

**Step 2: one Newton step from w = 0.** Software does not know the closed form, so let us do what it does. At w = 0 every probability is 0.5 and every weight p(1 − p) is 0.25. The gradient of the log-likelihood, Xᵀ(y − p), has an intercept entry (passes minus half of all students) and a slope entry (passes among those who attended minus half of them):

```math
X^\top(\mathbf{y} - \mathbf{p}) = \begin{pmatrix} 12 - 10 \\ 8 - 5 \end{pmatrix} = \begin{pmatrix} 2 \\ 3 \end{pmatrix}, \qquad X^\top S X = 0.25 \begin{pmatrix} 20 & 10 \\ 10 & 10 \end{pmatrix} = \begin{pmatrix} 5 & 2.5 \\ 2.5 & 2.5 \end{pmatrix}
```

The Newton step solves (XᵀSX) Δ = Xᵀ(y − p). The determinant is 5 · 2.5 − 2.5² = 6.25, so

```math
\Delta = \frac{1}{6.25}\begin{pmatrix} 2.5 & -2.5 \\ -2.5 & 5 \end{pmatrix}\begin{pmatrix} 2 \\ 3 \end{pmatrix} = \frac{1}{6.25}\begin{pmatrix} -2.5 \\ 10 \end{pmatrix} = \begin{pmatrix} -0.4 \\ 1.6 \end{pmatrix}
```

One step lands at (−0.4, 1.6), already close to (−0.4055, 1.7918).

**Step 3: keep going.** The script `worked_example.py` repeats the step:

| Step | Gradient before the step | w₀ | w₁ | Log-likelihood |
| --- | --- | --- | --- | --- |
| 1 | (2, 3) | −0.400000 | 1.600000 | −11.762977 |
| 2 | (0.302, 0.315) | −0.405462 | 1.782394 | −11.734211 |
| 3 | (0.015, 0.015) | −0.405465 | 1.791733 | −11.734141 |
| 4 | (4.2 × 10⁻⁵, 4.2 × 10⁻⁵) | −0.405465 | 1.791759 | −11.734141 |
| 5 | (3.3 × 10⁻¹⁰, 3.3 × 10⁻¹⁰) | −0.405465 | 1.791759 | −11.734141 |

The gradient goes 0.3, 0.015, 4 × 10⁻⁵, 3 × 10⁻¹⁰: the number of correct digits roughly doubles at each step. That is the *quadratic convergence* of Newton's method, and the reason logistic regression fits in a handful of passes over the data.

**Step 4: check the fit.** The fitted probabilities are σ(−0.4055 + 1.7918) = 0.8 for those who attended and σ(−0.4055) = 0.4 for those who did not: exactly the observed pass rates. They add up to 10 · 0.8 + 10 · 0.4 = 12, the number of passes, as the score equation for the intercept promises.

**Step 5: how sure are we?** The standard errors are the square roots of the diagonal of (XᵀSX)⁻¹ at the fit. For the slope this is 1.0206, which equals the classic formula for the log odds ratio of a 2 × 2 table, √(1/8 + 1/2 + 1/4 + 1/6). The 95% interval for the odds ratio is exp(1.7918 ± 1.96 · 1.0206), from 0.81 to 44.35. It contains 1: with twenty students, an odds ratio of 6 could still be chance.

**Step 6: what the libraries say.** statsmodels' `Logit` gives (−0.4055, 1.7918) with standard errors (0.6455, 1.0206), and scikit-learn's `LogisticRegression(alpha=0.0)` gives the same weights. With scikit-learn's default `alpha=1.0` you would get a slope shrunk toward zero, not the odds ratio.

## [L2] Python

Nine scripts, all run with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0 and statsmodels 0.15.0; their saved outputs are in the [code bundle](code/).

| Script | What it does |
| --- | --- |
| `worked_example.py` | The revision-session table of the worked example, by Newton's method and the libraries |
| `logistic.py` | Binary logistic regression from scratch, by gradient descent and by Newton's method, checked against statsmodels and scikit-learn, with standard errors and odds ratios |
| `curve_data.py` | The one-feature fit behind the chart in this layer |
| `softmax.py` | Ten-class softmax regression on handwritten digits, by Newton's method, checked against scikit-learn |
| `poisson.py` | A Poisson GLM for doctor visits by IRLS, overdispersion, and the negative binomial alternative |
| `practice_pipeline.py` | Scaling, a tuned penalty, cost-based thresholds and calibration (the in-practice layer) |
| `separation.py` | What separable data does to the fit (the theory layer) |
| `timings.py` | Timings for 1,000,000 rows (the Rust layer) |
| `export_data.py` | Writes the data and reference fits that the Rust crates read |

The main data set is the Wisconsin diagnostic breast-cancer data that ships with scikit-learn: 569 tumours, each described by 30 measurements of cell nuclei in a digitized image of a fine-needle aspirate (Street, Wolberg and Mangasarian, 1993), of which 212 are malignant. scikit-learn codes malignant as 0; the scripts recode it as 1, so that the model gives the probability of malignancy.

### Binary logistic regression from scratch: `logistic.py`

Three of the thirty features, standardized, so that each weight is per standard deviation: the mean radius of the nuclei, their texture (the spread of grey levels), and the mean number of concave points on their outline.

```python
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
```

Output:

```text
569 tumours, 212 malignant (37.3%); features: mean radius, mean texture, mean concave points

Newton (IRLS): 10 iterations; gradient descent: 1,093 iterations to 1e-6
max |ours - statsmodels Logit| = 1.3e-15
max |ours - scikit-learn (alpha=0)| = 2.0e-08
max |our standard errors - statsmodels| = 1.1e-16

  term                   weight     s.e.       z    p-value  odds ratio (95% CI)
  intercept              -0.656    0.208   -3.16    1.6e-03
  mean radius             2.311    0.441    5.24    1.6e-07   10.08 (4.25 to 23.95)
  mean texture            1.401    0.238    5.89    3.8e-09    4.06 (2.55 to 6.46)
  mean concave points     3.922    0.505    7.77    7.9e-15   50.51 (18.78 to 135.85)

log-likelihood -82.19; intercept only -375.72
deviance 164.38; null deviance 751.44; AIC 172.38
McFadden pseudo-R2 = 1 - (log-likelihood / intercept-only) = 0.781
sum of fitted probabilities 212.0000; number malignant 212

P(malignant) for a tumour at the average of all three features: 0.342
... with mean concave points one standard deviation higher: 0.963
slope of the curve at p: w * p * (1 - p); at p = 0.5 that is w / 4 = 0.981
```

**Reading it.**

- **Three fits, one answer.** Our Newton fit matches statsmodels to 10⁻¹⁵ and scikit-learn (with `alpha=0.0`) to 2 × 10⁻⁸, the tolerance of its L-BFGS solver. Our standard errors match statsmodels' to rounding.
- **Newton against gradient descent.** Newton's method needed 10 iterations; gradient descent with the largest safe fixed step needed 1,093 to get within 10⁻⁶. Each Newton step costs more (it solves a 4 × 4 system), but with few features that is nothing next to a pass over the data.
- **Odds ratios.** One standard deviation more of mean concave points multiplies the odds of malignancy by 50.5, with a 95% interval from 18.8 to 135.9; radius multiplies them by 10.1 and texture by 4.1. These are effects with the other two features held fixed, and mean radius and concave points are correlated (0.82), which widens both intervals.
- **In probabilities.** A tumour at the average of all three features has P(malignant) = 0.342; one standard deviation more of concave points, and it is 0.963. A weight's effect on the probability depends on where you start: the slope of the curve is w · p(1 − p), largest at p = 0.5, where it is w / 4. This "divide by 4" rule turns a logistic weight into a rough upper bound on its effect on the probability.
- **Fit.** The deviance (−2 times the log-likelihood) falls from 751.44 for the intercept-only model to 164.38. McFadden's pseudo-R², 1 − log L / log L₀, is 0.781; it is not a share of variance and is not comparable to the R² of chapter [12.1](../01-linear-regression/README.md). And the fitted probabilities add up to exactly 212, the number of malignant tumours.

### One feature, drawn

With one feature the whole model is a curve. `curve_data.py` fits P(malignant) = σ(−5.844 + 106.99 x) with x = mean concave points, in its raw units.

![The chance of malignancy climbs from near 0 to near 1 as concave points grow. curve.csv and points.csv from curve_data.py · 569 tumours, Wisconsin diagnostic breast-cancer data](images/1-the-chance-of-malignancy-climbs-from.png)

*curve.csv and points.csv from curve\_data.py · 569 tumours, Wisconsin diagnostic breast-cancer data*

The curve crosses 0.5 at x = 0.0546, and each 0.01 more multiplies the odds by e^(0.01 · 106.99) = 2.92. The rule "malignant if x > 0.0546" is right for 90.7% of the tumours; the curve adds what the rule cannot: how sure to be about each one.

### Ten classes: `softmax.py`

The 8 × 8 handwritten digits that ship with scikit-learn: 1,797 images of the digits 0 to 9, 64 pixel intensities each, split 75/25 with the classes in proportion. The script fits softmax regression by Newton's method on all 650 parameters (64 weights and an intercept per class) with scikit-learn's default penalty, α = 1, and compares with scikit-learn's `newton-cholesky` solver. The listing is in the [code bundle](code/); its central step builds the Hessian block by block, Xᵀ diag(p\_a(δ\_ab − p\_b)) X for each pair of classes (a, b), and takes the minimum-norm Newton step, because adding a constant to every intercept changes nothing.

```text
1347 training and 450 test images, 64 pixels, 10 classes
Newton's method: 10 iterations, 650 parameters
scikit-learn solver: newton-cholesky, 9 iterations
max |weights, ours - scikit-learn| = 4.1e-15
max |test probabilities, ours - scikit-learn| = 3.8e-15
intercepts sum to -8.0e-14; every pixel's 10 weights sum to at most 1.7e-14

penalized objective at the optimum: 93.8471
test accuracy 0.9711; test log loss 0.1143
errors: 13 of 450; most common: true 8 read as 1 (3 times)
mean confidence 0.960 on correct, 0.773 on wrong answers
```

**Reading it.** The two fits agree to 4 × 10⁻¹⁵. The penalty picks, out of all the equivalent weight sets, the one in which each pixel's ten weights sum to zero, and the intercepts too (to rounding). A linear model reads 97.1% of the test digits correctly; the most common mistake is an 8 read as a 1. The model is less sure when it is wrong (average confidence 0.773) than when it is right (0.960), which is what makes its probabilities useful for deciding which answers a person should check.

### Counts: a Poisson GLM, `poisson.py`

The RAND Health Insurance Experiment data that ships with statsmodels: 20,190 person-years from a randomized experiment on health insurance, with the number of outpatient doctor visits in the year (`mdvis`) and nine features: insurance terms (log coinsurance rate `lncoins`, an individual deductible plan `idp`, the log of a participation incentive `lpi`, and `fmde`, a function of the maximum dollar expenditure), a physical limitation `physlm`, the number of chronic diseases `disea`, and self-rated health (`hlthg`, `hlthf`, `hlthp` for good, fair and poor, against excellent). The data was used in Cameron and Trivedi's *Microeconometrics* (2005).

```python
"""A generalized linear model for counts: Poisson regression by IRLS, then a check for
overdispersion and the negative binomial alternative.

Data: RAND Health Insurance Experiment (statsmodels' randhie), 20,190 person-years.
Target: mdvis, the number of outpatient visits to a doctor in the year.
"""

import numpy as np
import statsmodels.api as sm
from sklearn.linear_model import PoissonRegressor

FEATURES = [
    "lncoins",
    "idp",
    "lpi",
    "fmde",
    "physlm",
    "disea",
    "hlthg",
    "hlthf",
    "hlthp",
]


def fit_poisson_irls(
    X: np.ndarray, y: np.ndarray, tol: float = 1e-10
) -> tuple[np.ndarray, int]:
    """IRLS for the log link: weights mu, working response eta + (y - mu) / mu."""
    w = np.zeros(X.shape[1])
    w[0] = np.log(y.mean())  # start at the intercept-only fit
    for it in range(1, 101):
        eta = X @ w
        mu = np.exp(eta)
        z = eta + (y - mu) / mu
        w_new = np.linalg.solve(X.T @ (X * mu[:, None]), X.T @ (mu * z))
        if np.max(np.abs(w_new - w)) < tol:
            return w_new, it
        w = w_new
    raise RuntimeError("IRLS did not converge")


df = sm.datasets.randhie.load_pandas().data
y = df["mdvis"].to_numpy(dtype=float)
F = df[FEATURES].to_numpy(dtype=float)
X = np.column_stack([np.ones(len(y)), F])
n, d = X.shape
print(
    f"{n} person-years; visits: mean {y.mean():.3f}, variance {y.var():.3f}, zeros {np.mean(y == 0):.1%}"
)

w, iters = fit_poisson_irls(X, y)
print(f"\nPoisson IRLS: {iters} iterations")
glm = sm.GLM(y, X, family=sm.families.Poisson()).fit(tol=1e-12)
skp = PoissonRegressor(alpha=0.0, solver="newton-cholesky", tol=1e-12).fit(F, y)
w_sk = np.concatenate([[skp.intercept_], skp.coef_])
print(f"max |ours - statsmodels GLM| = {np.max(np.abs(w - glm.params)):.1e}")
print(
    f"max |ours - scikit-learn PoissonRegressor(alpha=0)| = {np.max(np.abs(w - w_sk)):.1e}"
)

mu = np.exp(X @ w)
pearson = float(np.sum((y - mu) ** 2 / mu))
dev = float(
    2 * np.sum(np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0.0) - (y - mu))
)
phi = pearson / (n - d)
print(f"sum of fitted means {mu.sum():.1f} = total visits {y.sum():.0f}")
print(
    f"deviance {dev:.1f} on {n - d} degrees of freedom (statsmodels: {glm.deviance:.1f})"
)
print(
    f"Pearson dispersion = chi2 / (n - p) = {phi:.2f}  (1 if the Poisson variance were right)"
)

se_model = np.sqrt(np.diag(np.linalg.inv(X.T @ (X * mu[:, None]))))
robust = sm.GLM(y, X, family=sm.families.Poisson()).fit(cov_type="HC0")
nb = sm.NegativeBinomial(y, X).fit(disp=0, maxiter=200)
nb_alpha = float(nb.params[-1])
print("\n  term        rate ratio  s.e. Poisson  x sqrt(phi)  robust   NB rate ratio")
for j, name in enumerate(["intercept", *FEATURES]):
    print(
        f"  {name:10s} {np.exp(w[j]):10.3f} {se_model[j]:12.4f} {se_model[j] * np.sqrt(phi):11.4f}"
        f" {robust.bse[j]:8.4f} {np.exp(nb.params[j]):12.3f}"
    )
print(f"\nnegative binomial: alpha = {nb_alpha:.3f} (variance = mu + alpha mu^2)")
print(f"log-likelihood: Poisson {glm.llf:.1f}, negative binomial {nb.llf:.1f}")
print(f"AIC: Poisson {glm.aic:.1f}, negative binomial {nb.aic:.1f}")

# A check of the fitted distributions: how many people saw no doctor at all?
p0_pois = float(np.mean(np.exp(-mu)))
mu_nb = np.exp(X @ nb.params[:-1])
p0_nb = float(np.mean((1 + nb_alpha * mu_nb) ** (-1 / nb_alpha)))
print(
    f"share with zero visits: observed {np.mean(y == 0):.3f}, "
    f"Poisson {p0_pois:.3f}, negative binomial {p0_nb:.3f}"
)
```

Output:

```text
20190 person-years; visits: mean 2.860, variance 20.288, zeros 31.2%

Poisson IRLS: 7 iterations
max |ours - statsmodels GLM| = 6.9e-15
max |ours - scikit-learn PoissonRegressor(alpha=0)| = 2.9e-15
sum of fitted means 57752.0 = total visits 57752
deviance 83934.2 on 20180 degrees of freedom (statsmodels: 83934.2)
Pearson dispersion = chi2 / (n - p) = 6.28  (1 if the Poisson variance were right)

  term        rate ratio  s.e. Poisson  x sqrt(phi)  robust   NB rate ratio
  intercept       2.014       0.0112      0.0280   0.0286        1.942
  lncoins         0.949       0.0029      0.0072   0.0072        0.944
  idp             0.781       0.0106      0.0266   0.0268        0.765
  lpi             1.036       0.0018      0.0046   0.0046        1.042
  fmde            0.966       0.0016      0.0040   0.0041        0.963
  physlm          1.312       0.0122      0.0307   0.0331        1.309
  disea           1.035       0.0006      0.0014   0.0016        1.039
  hlthg           0.987       0.0093      0.0232   0.0224        0.957
  hlthf           1.056       0.0153      0.0384   0.0425        1.017
  hlthp           1.229       0.0263      0.0659   0.0770        1.195

negative binomial: alpha = 1.293 (variance = mu + alpha mu^2)
log-likelihood: Poisson -62419.6, negative binomial -43383.7
AIC: Poisson 124859.2, negative binomial 86789.3
share with zero visits: observed 0.312, Poisson 0.083, negative binomial 0.320
```

**Reading it.**

- **The same algorithm.** `fit_poisson_irls` is `fit_newton` from `logistic.py` with two lines changed: the mean is e^η instead of σ(η), and the weight is μ instead of p(1 − p). It agrees with statsmodels and scikit-learn to 10⁻¹⁴ in 7 iterations, and the fitted means add up to the 57,752 observed visits, as the intercept's score equation promises.
- **Rate ratios.** In a log-link model, e^w is a *rate ratio*: an individual deductible plan (`idp`) goes with 0.781 times the visits, a physical limitation with 1.312 times, each chronic disease with 1.035 times, all else held fixed. Because the insurance plans were assigned at random in this experiment, the insurance terms come closer to causal effects than the health variables do.
- **The Poisson variance is wrong here.** A Poisson count has variance equal to its mean, but these visits have mean 2.860 and variance 20.288. The Pearson dispersion, 6.28, says the variance is about six times what the model assumes. The weights are still consistent, but the model's standard errors are too small by about √6.28 ≈ 2.5. Multiplying them by √φ (*quasi-Poisson*) or using robust, sandwich standard errors gives nearly the same corrected values.
- **A better distribution.** The negative binomial lets the variance grow as μ + αμ²; its fitted α = 1.293, and its log-likelihood is about 19,000 higher than the Poisson's (AIC 86,789 against 124,859). The plainest check is the zeros: 31.2% of person-years had no visit, the Poisson model predicts 8.3%, the negative binomial 32.0%. The rate ratios hardly move; what changes is how uncertain they are and what the model says about individuals.

## [L3] Derivations

Seven derivations: where the sigmoid comes from, the gradient and Hessian, convexity, Newton's method as reweighted least squares, the softmax case, the GLM family in general, and the deviance.

### 1. Where the sigmoid comes from

Two independent routes lead to the same model, which is one reason it is so widely used.

**A hidden score with logistic noise.** Suppose a hidden quantity y\* = xᵀw + ε decides the outcome, y = 1 when y\* > 0. If ε has the standard logistic distribution, whose CDF is σ, then P(y = 1) = P(ε > −xᵀw) = σ(xᵀw). If ε is standard normal instead, the result is the *probit* model, P(y = 1) = Φ(xᵀw). The two curves differ mainly in the tails; logistic weights are about 1.6 to 1.8 times probit weights on the same data.

**Bayes' rule with Gaussian classes.** Suppose the features of each class are Gaussian with means μ₀, μ₁ and a shared covariance Σ, and the classes have prior probabilities π₀, π₁. The quadratic terms of the two log-densities cancel, and

```math
\log\frac{P(y = 1 \mid \mathbf{x})}{P(y = 0 \mid \mathbf{x})} = \underbrace{(\boldsymbol{\mu}_1 - \boldsymbol{\mu}_0)^\top \Sigma^{-1}}_{\mathbf{w}^\top} \mathbf{x} + \underbrace{\log\frac{\pi_1}{\pi_0} - \tfrac{1}{2}\boldsymbol{\mu}_1^\top\Sigma^{-1}\boldsymbol{\mu}_1 + \tfrac{1}{2}\boldsymbol{\mu}_0^\top\Sigma^{-1}\boldsymbol{\mu}_0}_{w_0}
```

The log-odds are linear in x, so P(y = 1 | x) = σ(w₀ + wᵀx). Linear discriminant analysis estimates the Gaussians and derives w; logistic regression estimates w directly and assumes nothing about how x is distributed. That is the *generative–discriminative pair* compared by Ng and Jordan (2001), taken up in chapter [12.6](../06-k-nn-and-naive-bayes/README.md). Note where the prior sits: in the intercept alone. Changing the class balance moves w₀ by log(π₁/π₀) and leaves the other weights alone, which the in-practice layer uses.

### 2. Gradient and Hessian

Write one term of the loss as ℓᵢ = log(1 + e^ηᵢ) − yᵢηᵢ. Its derivative in ηᵢ is σ(ηᵢ) − yᵢ = pᵢ − yᵢ, and its second derivative is σ′(ηᵢ) = pᵢ(1 − pᵢ). Since ηᵢ = xᵢᵀw, the chain rule gives

```math
\nabla L(\mathbf{w}) = \sum_{i} (p_i - y_i)\,\mathbf{x}_i = X^\top(\mathbf{p} - \mathbf{y}), \qquad \nabla^2 L(\mathbf{w}) = \sum_{i} p_i(1 - p_i)\,\mathbf{x}_i\mathbf{x}_i^\top = X^\top S X
```

The gradient has the same form as linear regression's, Xᵀ(ŷ − y): residuals weighted by features. That is no accident; it holds for every GLM with its canonical link (part 6).

### 3. Convexity

For any vector v, vᵀXᵀSXv = Σᵢ pᵢ(1 − pᵢ)(xᵢᵀv)² ≥ 0, so the Hessian is positive semidefinite everywhere and L is convex: every local minimum is a global one, and there are no bad starting points. If X has full column rank, the Hessian is positive definite at every finite w and L is strictly convex, so the minimizer is unique *if it exists*. Whether it exists is the subject of the theory layer.

Since 0 < p(1 − p) ≤ 1/4, the Hessian is at most XᵀX / 4. Gradient descent on L is therefore safe with step size 4 / λ\_max(XᵀX), or 4n / λ\_max(XᵀX) on the mean loss, the step `logistic.py` uses.

### 4. Newton's method is reweighted least squares

Newton's step for minimizing L is w\_new = w − (∇²L)⁻¹∇L = w + (XᵀSX)⁻¹Xᵀ(y − p). Pull XᵀS out of the right-hand side:

```math
\mathbf{w}_{\text{new}} = (X^\top S X)^{-1} X^\top S\,\mathbf{z}, \qquad \mathbf{z} = X\mathbf{w} + S^{-1}(\mathbf{y} - \mathbf{p}), \quad\text{i.e.}\quad z_i = \eta_i + \frac{y_i - p_i}{p_i(1 - p_i)}
```

That is the solution of a *weighted least-squares* problem: regress the *working response* z on X with weights pᵢ(1 − pᵢ). The weights change with w, so the regression is repeated: *iteratively reweighted least squares*, IRLS. Two readings help. The working response is a first-order Taylor expansion of the link around the current fit: zᵢ ≈ logit(yᵢ) linearized at pᵢ. And the weights say how much information each example carries: an example the model already predicts with p = 0.99 has weight 0.0099, one at p = 0.5 has weight 0.25.

Newton's method converges quadratically near the solution, as the worked example showed. Far from it, a full step can overshoot, so robust implementations halve the step until the loss decreases; on most data, starting from w = 0 (or from the intercept-only fit), full steps work.

### 5. Several classes

For the softmax, ∂ log p\_ik / ∂η\_ij = δ\_kj − p\_ij, where η\_ij = xᵢᵀw\_j. With L = −ΣᵢΣ\_k y\_ik log p\_ik and Σ\_k y\_ik = 1:

```math
\nabla_{\mathbf{w}_j} L = \sum_i (p_{ij} - y_{ij})\,\mathbf{x}_i, \qquad \nabla_{\mathbf{w}_a}\nabla_{\mathbf{w}_b}^\top L = \sum_i p_{ia}(\delta_{ab} - p_{ib})\,\mathbf{x}_i\mathbf{x}_i^\top
```

The same "prediction minus truth, times the features", now for each class. The Hessian has K × K blocks of size p × p; it is singular along the direction that adds the same vector to every w\_k, which is why `softmax.py` takes the minimum-norm Newton step, and why an L2 penalty selects the solution with Σ\_k w\_k = 0: shifting every w\_k by c leaves the loss unchanged and changes the penalty by K‖c‖² + 2cᵀΣ\_k w\_k, which is smallest when Σ\_k w\_k = 0.

### 6. The GLM family

A distribution is in the *exponential family* (with dispersion φ) if its density or mass function can be written

```math
f(y \mid \theta, \phi) = \exp\!\Big(\frac{y\theta - b(\theta)}{\phi} + c(y, \phi)\Big), \qquad \mathbb{E}[y] = \mu = b'(\theta), \qquad \mathop{\mathrm{Var}}(y) = \phi\, b''(\theta) = \phi\, V(\mu)
```

The Bernoulli has θ = logit p, b(θ) = log(1 + e^θ) and φ = 1; the Poisson has θ = log μ, b(θ) = e^θ and φ = 1; the Gaussian has θ = μ, b(θ) = θ²/2 and φ = σ². The *canonical link* sets θ = η = xᵀw. Then the log-likelihood is Σᵢ (yᵢηᵢ − b(ηᵢ))/φ plus terms without w, and

```math
\nabla \ell(\mathbf{w}) = \frac{1}{\phi} X^\top(\mathbf{y} - \boldsymbol{\mu}), \qquad -\nabla^2 \ell(\mathbf{w}) = \frac{1}{\phi} X^\top W X, \quad W = \mathop{\mathrm{diag}}\big(V(\mu_i)\big)
```

Every canonical GLM therefore has the score equations Xᵀ(y − μ) = 0, a concave log-likelihood, and the same IRLS with weights V(μᵢ) and working response ηᵢ + (yᵢ − μᵢ)/V(μᵢ). For Poisson regression, V(μ) = μ, which is exactly the two-line change from `fit_newton` to `fit_poisson_irls`. With a non-canonical link g, IRLS uses weights 1 / (V(μ) g′(μ)²) and working response η + (y − μ) g′(μ); this *Fisher scoring* is the unified procedure of Nelder and Wedderburn (1972). Note that φ cancels from the IRLS step: the weights do not depend on it, only the standard errors do.

### 7. Deviance

The *deviance* compares the model with the *saturated* model, which fits each observation exactly: D = 2(ℓ\_saturated − ℓ\_model). It is the GLM's sum of squares.

| Family | Deviance |
| --- | --- |
| Gaussian | Σ(yᵢ − μᵢ)² (the residual sum of squares) |
| Bernoulli | −2Σ\[yᵢ log pᵢ + (1 − yᵢ) log(1 − pᵢ)\] = 2 × log loss |
| Poisson | 2Σ\[yᵢ log(yᵢ/μᵢ) − (yᵢ − μᵢ)\] (the first term is 0 when yᵢ = 0) |

For nested models, the drop in deviance is the likelihood-ratio statistic, approximately χ² with as many degrees of freedom as added weights. For the breast-cancer model, three features cut the deviance from 751.44 to 164.38, a drop of 587 on 3 degrees of freedom: overwhelming evidence that the features matter. For ungrouped 0/1 data, though, the deviance itself is not χ²-distributed and is not a goodness-of-fit test; the calibration checks of the in-practice layer do that job.

## [L3] In practice

Fitting a logistic regression is the easy part. The decisions that matter in practice are about scaling, the penalty, what to measure, where to put the threshold, and whether the probabilities can be trusted.

### A workflow

1. Split off a test set first, stratified so both parts keep the class balance.
2. Put the preprocessing (scaling, one-hot encoding) and the model in one pipeline, so cross-validation never sees statistics of its held-out fold.
3. Choose the penalty by cross-validated *log loss*, not accuracy: log loss rewards honest probabilities, accuracy only the side of 0.5 they fall on.
4. Report log loss and the Brier score (probabilities), ROC AUC (ranking) and the confusion matrix at the threshold you will use (decisions), each against a baseline that predicts the class rate.
5. Pick the threshold from the costs of the two kinds of error.
6. Check calibration: among the cases given about 0.7, do about 70% turn out positive?

### A complete example: `practice_pipeline.py`

All 30 breast-cancer features, split 70/30; then, for calibration, a harder problem from the RAND data: did a person see a doctor at all in the year?

```python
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
```

Output:

```text
train 398 (37.2% malignant), test 171 (37.4%)

raw features: 100 iterations, convergence warning: True
standardized: 19 iterations

chosen alpha = 1
                  log loss   Brier    accuracy  ROC AUC
  prior only        0.6612   0.2342    0.6257     0.5
  logistic (tuned)  0.1071   0.0327    0.9532    0.9917
  largest weights: radius error +1.26, worst radius +1.02, worst symmetry +0.95

threshold 0.500: missed cancers 4, false alarms 4, caught 60 of 64; cost 44

threshold 0.091: missed cancers 1, false alarms 14, caught 63 of 64; cost 24

any doctor visit: 20190 person-years, 13882 with a visit (0.688)
out-of-fold predictions; shift = log(6308 / 13882) = -0.789
  model                   mean pred  log loss   Brier   ROC AUC
  logistic                  0.688    0.5890   0.2013   0.6540
  balanced weights          0.514    0.6560   0.2324   0.6540
  naive Bayes               0.619    0.6955   0.2196   0.6288
  balanced, shifted back    0.688    0.5891   0.2013   0.6540

reliability, 10 bins of 2,019 person-years: mean predicted -> observed
  logistic          balanced weights   naive Bayes
  0.473 -> 0.458   0.294 -> 0.460   0.399 -> 0.528
  0.565 -> 0.568   0.373 -> 0.568   0.439 -> 0.570
  0.618 -> 0.612   0.424 -> 0.609   0.463 -> 0.579
  0.650 -> 0.636   0.458 -> 0.638   0.493 -> 0.642
  0.671 -> 0.676   0.481 -> 0.679   0.535 -> 0.691
  0.699 -> 0.725   0.514 -> 0.722   0.637 -> 0.733
  0.733 -> 0.747   0.555 -> 0.747   0.692 -> 0.752
  0.770 -> 0.789   0.603 -> 0.789   0.729 -> 0.789
  0.820 -> 0.794   0.673 -> 0.796   0.832 -> 0.768
  0.877 -> 0.870   0.764 -> 0.870   0.970 -> 0.824
```

**Reading it.**

- **Scale your features.** On the raw breast-cancer features, whose scales range from about 0.001 to over 1,000, scikit-learn's default solver stopped at its limit of 100 iterations with a convergence warning; standardized, it converged in 19. Scaling changes the conditioning of the problem, not just the meaning of the penalty.
- **The tuned model.** Cross-validated log loss chose α = 1 from 25 values between 0.001 and 1,000 (here scikit-learn's default happened to be the best of the grid). On the test set the model's log loss is 0.1071 against 0.6612 for predicting the class rate, accuracy 95.3% and ROC AUC 0.9917. With 30 correlated features the individual weights are not worth interpreting: the largest belong to radius error, worst radius and worst symmetry, but other correlated features share their effect.
- **The threshold is a decision, not a property of the model.** At 0.5 the model misses 4 of 64 cancers and raises 4 false alarms. If a missed cancer costs ten times a false alarm, the right threshold is 1/(1 + 10) = 0.091: it misses one cancer and raises 14 false alarms, and the total cost falls from 44 to 24. Same model, same probabilities, a different decision.
- **Calibration** is checked on a harder problem, below.

![Logistic regression predicts the observed rates;. reliability.csv from practice_pipeline.py · RAND Health Insurance Experiment, 20,190 person-years, 5-fold out-of-fold predictions](images/2-logistic-regression-predicts-the-observed-rates.png)

*reliability.csv from practice\_pipeline.py · RAND Health Insurance Experiment, 20,190 person-years, 5-fold out-of-fold predictions*

**Calibration, read from the chart.** Whether a person saw a doctor in the year is hard to predict from insurance terms and health status: ROC AUC is only 0.654. But logistic regression's probabilities are honest: in each tenth of the predictions, the observed share is close to the average prediction, from 0.473 → 0.458 at the bottom to 0.877 → 0.870 at the top. A model can rank cases poorly and still be well calibrated, or rank them well and be badly calibrated; the two are different properties, and chapter [12.4](../04-evaluation-and-metrics/README.md) measures both.

- **Class weights move the intercept, not the ranking.** `class_weight="balanced"` weights each class as if they were equally common. The model's ranking is unchanged (AUC 0.6540 for both), but every prediction is lower: the average is 0.514, while the observed rate is 0.688. The derivations layer explains why: the class balance sits in the intercept. Subtracting log(6308/13882) = −0.789 from every logit undoes it exactly enough to bring the log loss back from 0.6560 to 0.5891.
- **Naive Bayes is miscalibrated in a different way.** Assuming the features independent given the class double-counts correlated evidence, which pushes its probabilities toward the extremes: its top tenth predicts 0.970 but sees 0.824, as Niculescu-Mizil and Caruana (2005) found for naive Bayes generally.

### Imbalanced classes

When positives are rare (fraud, disease, clicks), three common responses have very different effects:

| Response | Effect on the probabilities | When to use it |
| --- | --- | --- |
| Keep the data as is, move the threshold | Calibrated probabilities; the decision rule changes | The default: costs decide the threshold |
| Class weights or oversampling | Every logit shifted by log(w₁/w₀); ranking unchanged | Only for a solver or a metric that needs balance, and shift back before using probabilities |
| Undersample the majority class | Same shift, plus less data | When data is too big; correct the intercept |

If you keep every positive and a fraction r of the negatives, the sample odds are the true odds divided by r, so the true logit is the fitted logit plus log r: add log r to the intercept. King and Zeng (2001) call this *prior correction*, and add a small-sample bias correction for rare events, where logistic regression tends to underestimate their probability.

### Reading coefficients without fooling yourself

- **Odds ratios are not risk ratios.** An odds ratio of 2 doubles the odds, not the probability: from 0.5 to 0.67, but from 0.01 to about 0.02. The two agree only when the event is rare. When an audience will read "twice as likely", report predicted probabilities at meaningful feature values, as `logistic.py` did.
- **Divide by 4.** w/4 is the largest possible change in probability per unit of the feature, reached at p = 0.5.
- **Units.** A weight per standard deviation and a weight per raw unit are both correct and differ by the standard deviation; say which one you report.
- **Odds ratios change when you add features, even unrelated ones.** Unlike linear regression, adding a feature that predicts y but is independent of x still changes x's odds ratio (it moves toward the larger, *conditional* effect). This *non-collapsibility* means odds ratios from models with different features cannot be compared directly.
- **Penalized weights are biased.** scikit-learn's default `alpha=1.0` shrinks every weight; for inference use an unpenalized fit (statsmodels, or `alpha=0.0`) and its standard errors.

### Common mistakes

- Reading probabilities from a model trained with class weights or on undersampled data, without shifting back.
- Reporting accuracy alone on imbalanced data, where predicting the majority class already scores high.
- Using 0.5 as the threshold without asking what each kind of error costs.
- Fitting the scaler on all the data before cross-validation.
- Trusting standard errors or p-values from a model whose classes are separated (the theory layer) or whose features were selected on the same data.
- Using a Poisson model on overdispersed counts without correcting the standard errors.

### Choosing a tool

| Need | Tool |
| --- | --- |
| Inference: odds ratios, standard errors, tests | statsmodels `Logit` or `GLM(..., family=Binomial())`, unpenalized |
| Prediction, tabular data | scikit-learn `LogisticRegressionCV` in a `Pipeline` with a scaler |
| Very many sparse features (text, one-hot) | scikit-learn with `solver="saga"` or `SGDClassifier(loss="log_loss")` |
| Counts or rates | statsmodels `GLM` with `Poisson()` (check dispersion; else `NegativeBinomial`), or scikit-learn `PoissonRegressor` |
| Probabilities from another model | scikit-learn `CalibratedClassifierCV` (Platt scaling or isotonic regression) |
| Rust | the chapter's `logit-rs` (IRLS) or linfa-logistic on standardized features with a tight tolerance (the Rust layer) |

## [L3–L4] Rust

Two crates, both on Rust 1.100.1 (edition 2024). `logit-rs` has no dependencies: it fits logistic and Poisson regression by IRLS, with an optional L2 penalty, standard errors and a check for separation. `logit-ext` runs linfa-logistic 0.9.0 on the same problems and compares. Both pass `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and their tests.

### Design

The derivations layer showed that every Newton step needs only two sums over the rows: H = XᵀVX, a (p + 1) × (p + 1) matrix, and g = Xᵀ(y − μ), a vector. So each step is one streaming pass that accumulates them, followed by a tiny Cholesky solve; memory is O(p²), whatever n is, as with the Gram matrix of chapters [12.1](../01-linear-regression/README.md) and [12.2](../02-regularization/README.md). The difference from linear regression is that the weights V depend on the current fit, so the pass is repeated, a handful of times. The family is an enum with three methods (mean, variance, unit deviance), which is all IRLS needs to know about it. Errors are values (`Result<Fit, FitError>`), including the one that matters most in practice: classes that are separated.

### The library: `src/lib.rs`

```rust
//! Generalized linear models by iteratively reweighted least squares (IRLS), with no
//! dependencies. Two families, each with its canonical link:
//!
//!   Logistic: y in {0, 1}, mean = sigmoid(eta), variance mu (1 - mu)
//!   Poisson:  y in {0, 1, 2, ...}, mean = exp(eta), variance mu
//!
//! With a canonical link, Newton's method and Fisher scoring coincide: each step solves
//! (X^T V X + alpha D) step = X^T (y - mu) - alpha D w, where V = diag(variance) and D is
//! the identity without its intercept entry. Each step is one streaming pass over the rows,
//! so memory is O(p^2) whatever the number of rows. The penalty alpha / 2 ||w||^2 (intercept
//! excluded) matches scikit-learn's LogisticRegression(alpha) and linfa-logistic's alpha.

use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Family {
    Logistic,
    Poisson,
}

impl Family {
    /// The inverse link: the mean for a linear predictor eta.
    pub fn mean(self, eta: f64) -> f64 {
        match self {
            Family::Logistic => {
                // exp of a non-positive number only, so it never overflows
                let e = (-eta.abs()).exp();
                if eta >= 0.0 {
                    1.0 / (1.0 + e)
                } else {
                    e / (1.0 + e)
                }
            }
            Family::Poisson => eta.exp(),
        }
    }

    pub fn variance(self, mu: f64) -> f64 {
        match self {
            Family::Logistic => mu * (1.0 - mu),
            Family::Poisson => mu,
        }
    }

    /// The contribution of one row to the deviance, 2 (log L(saturated) - log L(model)).
    pub fn unit_deviance(self, y: f64, eta: f64) -> f64 {
        match self {
            // -2 log L for a 0/1 outcome, written with logaddexp to stay finite
            Family::Logistic => 2.0 * (log1p_exp(eta) - y * eta),
            Family::Poisson => {
                let mu = eta.exp();
                let ylog = if y > 0.0 { y * (y.ln() - eta) } else { 0.0 };
                2.0 * (ylog - (y - mu))
            }
        }
    }

    fn check(self, y: f64) -> bool {
        match self {
            Family::Logistic => y == 0.0 || y == 1.0,
            Family::Poisson => y >= 0.0 && y.is_finite(),
        }
    }

    fn link_of_mean(self, ybar: f64) -> f64 {
        match self {
            Family::Logistic => (ybar / (1.0 - ybar)).ln(),
            Family::Poisson => ybar.ln(),
        }
    }
}

/// log(1 + e^z) without overflow.
fn log1p_exp(z: f64) -> f64 {
    if z > 0.0 {
        z + (-z).exp().ln_1p()
    } else {
        z.exp().ln_1p()
    }
}

#[derive(Debug, Clone, PartialEq)]
pub enum FitError {
    EmptyData,
    DimensionMismatch {
        expected: usize,
        found: usize,
    },
    InvalidParameter(&'static str),
    /// Row `i` has an outcome the family does not allow (or a non-finite feature).
    BadRow(usize),
    /// Every point is fitted perfectly: the classes are separated and, without a
    /// penalty, the maximum-likelihood weights are infinite.
    Separated {
        iterations: usize,
    },
    /// X^T V X + alpha D is not positive definite (collinear features, or saturated fits).
    NotPositiveDefinite,
    NoConvergence {
        iterations: usize,
    },
}

impl fmt::Display for FitError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FitError::EmptyData => write!(f, "no rows"),
            FitError::DimensionMismatch { expected, found } => {
                write!(f, "expected {expected} values, found {found}")
            }
            FitError::InvalidParameter(msg) => write!(f, "invalid parameter: {msg}"),
            FitError::BadRow(i) => write!(f, "row {i} has an invalid outcome or feature"),
            FitError::Separated { iterations } => write!(
                f,
                "the classes are separated (after {iterations} iterations every point is fitted \
                 perfectly); the weights are infinite without a penalty"
            ),
            FitError::NotPositiveDefinite => write!(f, "the weighted Gram matrix is singular"),
            FitError::NoConvergence { iterations } => {
                write!(f, "no convergence in {iterations} iterations")
            }
        }
    }
}

impl std::error::Error for FitError {}

#[derive(Debug, Clone, Copy)]
pub struct Glm {
    pub family: Family,
    /// L2 penalty strength on the non-intercept weights (0 = maximum likelihood).
    pub alpha: f64,
    /// Stop when no weight moves more than this in one Newton step.
    pub tol: f64,
    pub max_iter: usize,
}

impl Glm {
    pub fn new(family: Family) -> Self {
        Glm {
            family,
            alpha: 0.0,
            tol: 1e-10,
            max_iter: 100,
        }
    }

    pub fn alpha(mut self, alpha: f64) -> Self {
        self.alpha = alpha;
        self
    }
}

#[derive(Debug, Clone)]
pub struct Fit {
    /// Intercept first, then one weight per feature.
    pub weights: Vec<f64>,
    /// Standard errors from the inverse of X^T V X at the solution (meaningful for alpha = 0).
    pub std_errors: Vec<f64>,
    pub deviance: f64,
    pub iterations: usize,
    /// Passes over the data, including the last one at the solution.
    pub passes: usize,
}

impl Fit {
    pub fn linear_predictor(&self, x: &[f64]) -> f64 {
        self.weights[0] + dot(&self.weights[1..], x)
    }
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// One pass: H = X^T V X (upper triangle), g = X^T (y - mu), and the deviance.
/// x is row-major with p columns; the intercept column of ones is implicit.
fn pass(family: Family, x: &[f64], y: &[f64], p: usize, w: &[f64]) -> (Vec<f64>, Vec<f64>, f64) {
    let q = p + 1;
    let mut h = vec![0.0; q * q];
    let mut g = vec![0.0; q];
    let mut dev = 0.0;
    for (row, &yi) in x.chunks_exact(p).zip(y) {
        let eta = w[0] + dot(&w[1..], row);
        let mu = family.mean(eta);
        let v = family.variance(mu);
        let r = yi - mu;
        dev += family.unit_deviance(yi, eta);
        // intercept row of H and g
        h[0] += v;
        g[0] += r;
        for j in 0..p {
            let vx = v * row[j];
            h[j + 1] += vx; // (0, j + 1)
            g[j + 1] += r * row[j];
            let hrow = &mut h[(j + 1) * q..(j + 2) * q];
            for k in j..p {
                hrow[k + 1] += vx * row[k];
            }
        }
    }
    (h, g, dev)
}

/// Cholesky factorization in place (lower triangle) of a symmetric matrix stored in full,
/// of which only the upper triangle is filled.
fn cholesky(a: &mut [f64], q: usize) -> Result<(), FitError> {
    for i in 0..q {
        for j in 0..i {
            a[i * q + j] = a[j * q + i]; // mirror the upper triangle
        }
    }
    for j in 0..q {
        let d = a[j * q + j] - (0..j).map(|k| a[j * q + k] * a[j * q + k]).sum::<f64>();
        if d.is_nan() || d <= 1e-300 {
            return Err(FitError::NotPositiveDefinite);
        }
        let ljj = d.sqrt();
        a[j * q + j] = ljj;
        for i in j + 1..q {
            let s = a[i * q + j] - (0..j).map(|k| a[i * q + k] * a[j * q + k]).sum::<f64>();
            a[i * q + j] = s / ljj;
        }
    }
    Ok(())
}

/// Solves L L^T x = b, given the factor from `cholesky`.
fn chol_solve(l: &[f64], q: usize, b: &[f64]) -> Vec<f64> {
    let mut z = b.to_vec();
    for i in 0..q {
        z[i] = (z[i] - (0..i).map(|k| l[i * q + k] * z[k]).sum::<f64>()) / l[i * q + i];
    }
    for i in (0..q).rev() {
        z[i] = (z[i] - (i + 1..q).map(|k| l[k * q + i] * z[k]).sum::<f64>()) / l[i * q + i];
    }
    z
}

impl Glm {
    pub fn fit(&self, x: &[f64], y: &[f64], p: usize) -> Result<Fit, FitError> {
        let n = y.len();
        if n == 0 {
            return Err(FitError::EmptyData);
        }
        if x.len() != n * p {
            return Err(FitError::DimensionMismatch {
                expected: n * p,
                found: x.len(),
            });
        }
        if self.alpha.is_nan() || self.alpha < 0.0 || self.tol.is_nan() || self.tol <= 0.0 {
            return Err(FitError::InvalidParameter("need alpha >= 0 and tol > 0"));
        }
        for (i, (row, &yi)) in x.chunks_exact(p).zip(y).enumerate() {
            if !self.family.check(yi) || row.iter().any(|v| !v.is_finite()) {
                return Err(FitError::BadRow(i));
            }
        }
        let q = p + 1;
        let ybar = y.iter().sum::<f64>() / n as f64;
        let mut w = vec![0.0; q];
        if ybar > 0.0 && (self.family == Family::Poisson || ybar < 1.0) {
            w[0] = self.family.link_of_mean(ybar); // start at the intercept-only fit
        }
        let mut passes = 0;
        for iteration in 1..=self.max_iter {
            let (mut h, mut g, dev) = pass(self.family, x, y, p, &w);
            passes += 1;
            if self.alpha == 0.0 && self.family == Family::Logistic && dev < 1e-6 {
                return Err(FitError::Separated {
                    iterations: iteration,
                });
            }
            for j in 1..q {
                h[j * q + j] += self.alpha;
                g[j] -= self.alpha * w[j];
            }
            cholesky(&mut h, q)?;
            let step = chol_solve(&h, q, &g);
            let mut max_step: f64 = 0.0;
            for (wj, sj) in w.iter_mut().zip(&step) {
                *wj += sj;
                max_step = max_step.max(sj.abs());
            }
            if !max_step.is_finite() {
                return Err(FitError::NotPositiveDefinite);
            }
            if max_step < self.tol {
                // One more pass at the solution for the deviance and the standard errors.
                let (mut h, _, deviance) = pass(self.family, x, y, p, &w);
                passes += 1;
                cholesky(&mut h, q)?;
                let std_errors = (0..q)
                    .map(|j| {
                        let mut e = vec![0.0; q];
                        e[j] = 1.0;
                        chol_solve(&h, q, &e)[j].sqrt()
                    })
                    .collect();
                return Ok(Fit {
                    weights: w,
                    std_errors,
                    deviance,
                    iterations: iteration,
                    passes,
                });
            }
        }
        Err(FitError::NoConvergence {
            iterations: self.max_iter,
        })
    }
}
```

The tests module at the end of the file (in the [code bundle](code/)) has six tests: the 2 × 2 table of the worked example gives log 6 and the classic standard error to 10⁻¹⁰; the first Newton step from zero is (−0.4, 1.6), as computed by hand; on simulated data, for both families, the score Xᵀ(y − μ) is zero to 10⁻⁸ at the solution and the fitted means add up to the observed total; a two-group Poisson model gives the log rate ratio exactly; separated classes give `FitError::Separated`, and a penalty fixes them; and bad input is reported, not panicked on.

```text
running 6 tests
test tests::bad_input_is_reported ... ok
test tests::poisson_with_two_groups_gives_the_log_rate_ratio ... ok
test tests::first_newton_step_matches_the_hand_calculation ... ok
test tests::separated_classes_are_reported_and_a_penalty_fixes_them ... ok
test tests::score_is_zero_and_means_match_counts_at_the_solution ... ok
test tests::two_by_two_table_gives_the_log_odds_ratio ... ok
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### A program that uses it: `src/main.rs`

The program fits the worked example, the three-feature breast-cancer model, all 30 features with and without a penalty, the Poisson model of doctor visits, and a 1,000,000-row problem, comparing against reference fits that `export_data.py` saved from statsmodels and scikit-learn.

```rust
use logit_rs::{Family, Glm};
use std::collections::HashMap;
use std::time::Instant;

type Table = (Vec<String>, Vec<Vec<f64>>);

fn read_csv(path: &str) -> Result<Table, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut lines = text.lines();
    let header = lines.next().ok_or("empty file")?;
    let names = header.split(',').map(str::to_string).collect();
    let mut rows = Vec::new();
    for line in lines.filter(|l| !l.is_empty()) {
        rows.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok((names, rows))
}

/// The reference fits written by python/export_data.py, by name.
fn read_reference(path: &str) -> Result<HashMap<String, Vec<f64>>, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut out: HashMap<String, Vec<f64>> = HashMap::new();
    for line in text.lines().skip(1) {
        let mut parts = line.split(',');
        let (name, _, value) = (parts.next(), parts.next(), parts.next());
        if let (Some(name), Some(value)) = (name, value) {
            out.entry(name.to_string())
                .or_default()
                .push(value.parse()?);
        }
    }
    Ok(out)
}

/// Picks columns from a table and standardizes them (population standard deviation).
fn standardized(rows: &[Vec<f64>], cols: &[usize]) -> Vec<f64> {
    let n = rows.len() as f64;
    let stats: Vec<(f64, f64)> = cols
        .iter()
        .map(|&c| {
            let mean = rows.iter().map(|r| r[c]).sum::<f64>() / n;
            let var = rows.iter().map(|r| (r[c] - mean).powi(2)).sum::<f64>() / n;
            (mean, var.sqrt())
        })
        .collect();
    rows.iter()
        .flat_map(|r| cols.iter().zip(&stats).map(|(&c, (m, s))| (r[c] - m) / s))
        .collect()
}

fn max_diff(a: &[f64], b: &[f64]) -> f64 {
    a.iter()
        .zip(b)
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let reference = read_reference("../python/reference.csv")?;

    // 1. The worked example: 20 students, attended the revision session or not.
    let x: Vec<f64> = (0..20).map(|i| if i < 10 { 1.0 } else { 0.0 }).collect();
    let y = [[1.0; 8].as_slice(), &[0.0; 2], &[1.0; 4], &[0.0; 6]].concat();
    let fit = Glm::new(Family::Logistic).fit(&x, &y, 1)?;
    println!(
        "revision session: intercept {:.4}, slope {:.4} (log 6 = {:.4}), s.e. {:.4}, {} iterations",
        fit.weights[0],
        fit.weights[1],
        6.0f64.ln(),
        fit.std_errors[1],
        fit.iterations
    );

    // 2. Breast cancer, three standardized features: against statsmodels.
    let (names, rows) = read_csv("../python/breast_cancer.csv")?;
    let col = |name: &str| names.iter().position(|c| c == name).unwrap();
    let target = col("malignant");
    let y: Vec<f64> = rows.iter().map(|r| r[target]).collect();
    let three = [
        col("mean_radius"),
        col("mean_texture"),
        col("mean_concave_points"),
    ];
    let x3 = standardized(&rows, &three);
    let fit = Glm::new(Family::Logistic).fit(&x3, &y, 3)?;
    println!("\nbreast cancer, 3 features: {} iterations", fit.iterations);
    println!(
        "  weights {:?}",
        fit.weights
            .iter()
            .map(|w| (w * 1e3).round() / 1e3)
            .collect::<Vec<_>>()
    );
    println!(
        "  max |Rust - statsmodels|: weights {:.1e}, standard errors {:.1e}",
        max_diff(&fit.weights, &reference["logit3"]),
        max_diff(&fit.std_errors, &reference["logit3_se"])
    );

    // 3. All 30 features: separated without a penalty, fine with alpha = 1.
    let all: Vec<usize> = (0..30).collect();
    let x30 = standardized(&rows, &all);
    match Glm::new(Family::Logistic).fit(&x30, &y, 30) {
        Ok(f) => println!("\n30 features, no penalty: fitted?! {:?}", &f.weights[..3]),
        Err(e) => println!("\n30 features, no penalty: {e}"),
    }
    let fit = Glm::new(Family::Logistic).alpha(1.0).fit(&x30, &y, 30)?;
    println!(
        "30 features, alpha = 1: {} iterations, max |Rust - scikit-learn| = {:.1e}",
        fit.iterations,
        max_diff(&fit.weights, &reference["ridge30"])
    );

    // 4. Poisson regression on the RAND data: against statsmodels.
    let (_, rows) = read_csv("../python/randhie.csv")?;
    let p = rows[0].len() - 1; // the last column is the count
    let y: Vec<f64> = rows.iter().map(|r| r[p]).collect();
    let x: Vec<f64> = rows.iter().flat_map(|r| r[..p].to_vec()).collect();
    let fit = Glm::new(Family::Poisson).fit(&x, &y, p)?;
    let pearson: f64 = x
        .chunks_exact(p)
        .zip(&y)
        .map(|(r, yi)| {
            let mu = Family::Poisson.mean(fit.linear_predictor(r));
            (yi - mu).powi(2) / mu
        })
        .sum();
    println!(
        "\nPoisson, {} person-years: {} iterations, max |Rust - statsmodels| = {:.1e}",
        y.len(),
        fit.iterations,
        max_diff(&fit.weights, &reference["poisson"])
    );
    println!(
        "  deviance {:.1}, Pearson dispersion {:.2}",
        fit.deviance,
        pearson / (y.len() - p - 1) as f64
    );

    // 5. Scale: 1,000,000 rows x 10 features.
    let (n, p) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64
    };
    let w_true = [0.5, -1.0, 0.75, 0.0, 0.0, 0.25, 0.0, -0.5, 0.0, 0.1];
    // features uniform on (-1.7, 1.7), close to unit variance
    let x: Vec<f64> = (0..n * p).map(|_| 3.4 * (uniform() - 0.5)).collect();
    let y: Vec<f64> = x
        .chunks_exact(p)
        .map(|r| {
            let prob = Family::Logistic
                .mean(-1.0 + r.iter().zip(&w_true).map(|(a, b)| a * b).sum::<f64>());
            f64::from(uniform() < prob)
        })
        .collect();
    let t = Instant::now();
    let fit = Glm::new(Family::Logistic).fit(&x, &y, p)?;
    let secs = t.elapsed().as_secs_f64();
    println!(
        "\n1,000,000 x 10 logistic: {} iterations, {} passes, {:.1} ms ({:.1} ms per pass)",
        fit.iterations,
        fit.passes,
        secs * 1e3,
        secs * 1e3 / fit.passes as f64
    );
    println!(
        "  max |w - w_true| = {:.4}, intercept {:.4}",
        max_diff(&fit.weights[1..], &w_true),
        fit.weights[0]
    );
    Ok(())
}
```

Output (the fourth of four runs):

```text
revision session: intercept -0.4055, slope 1.7918 (log 6 = 1.7918), s.e. 1.0206, 5 iterations

breast cancer, 3 features: 9 iterations
  weights [-0.656, 2.311, 1.401, 3.922]
  max |Rust - statsmodels|: weights 1.2e-14, standard errors 7.8e-16

30 features, no penalty: the classes are separated (after 30 iterations every point is fitted perfectly); the weights are infinite without a penalty
30 features, alpha = 1: 10 iterations, max |Rust - scikit-learn| = 1.6e-11

Poisson, 20190 person-years: 7 iterations, max |Rust - statsmodels| = 1.5e-14
  deviance 83934.2, Pearson dispersion 6.28

1,000,000 x 10 logistic: 6 iterations, 7 passes, 514.0 ms (73.4 ms per pass)
  max |w - w_true| = 0.0058, intercept -1.0037
```

**Reading it.** The crate reproduces the worked example, statsmodels' breast-cancer fit and standard errors to 10⁻¹⁴, scikit-learn's penalized 30-feature fit to 10⁻¹¹, and statsmodels' Poisson fit to 10⁻¹⁴, with the same dispersion of 6.28. On all 30 unpenalized features it does not return weights at all: after 30 Newton iterations every tumour is fitted perfectly, and it reports the separation instead. On a million rows it needs 6 Newton steps plus a final pass for the standard errors, 7 passes in all, and recovers the true weights to 0.0058.

### The library route: linfa-logistic

`logit-ext` uses linfa 0.9.0 and linfa-logistic 0.9.0 (on ndarray 0.16). linfa-logistic minimizes the same penalized objective, Σ log(1 + e^(−sᵢzᵢ)) + α/2 ‖w‖² with labels sᵢ = ±1 and the intercept unpenalized, by L-BFGS (memory 10, More–Thuente line search), with defaults α = 1, at most 100 iterations, and a gradient tolerance of 10⁻⁴. Its binary model treats the larger of the two labels as the positive class.

```rust
//! The library route: linfa-logistic 0.9 (L-BFGS) on the same problems as logit-rs (IRLS).
//! linfa-logistic minimizes sum log(1 + exp(-s z)) + alpha/2 ||w||^2, s = +1 / -1, with the
//! intercept unpenalized: the same objective as logit-rs and scikit-learn's alpha.

use linfa::prelude::*;
use linfa_logistic::{LogisticRegression, MultiLogisticRegression};
use logit_rs::{Family, Glm};
use ndarray::{Array1, Array2};
use std::time::Instant;

fn read_csv(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut rows = Vec::new();
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        rows.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok(rows)
}

fn standardize(x: &Array2<f64>) -> Array2<f64> {
    let mean = x.mean_axis(ndarray::Axis(0)).unwrap();
    let sd = x.std_axis(ndarray::Axis(0), 0.0);
    (x - &mean) / &sd
}

/// The penalized objective both libraries minimize, at intercept b and weights w.
fn objective(x: &Array2<f64>, y: &Array1<usize>, b: f64, w: &[f64], alpha: f64) -> f64 {
    let loss: f64 = x
        .rows()
        .into_iter()
        .zip(y)
        .map(|(r, &yi)| {
            let z = b + r.iter().zip(w).map(|(a, c)| a * c).sum::<f64>();
            let m = if yi == 1 { z } else { -z };
            if m > 0.0 {
                (-m).exp().ln_1p()
            } else {
                -m + m.exp().ln_1p()
            }
        })
        .sum();
    loss + 0.5 * alpha * w.iter().map(|v| v * v).sum::<f64>()
}

fn max_diff(a: &[f64], b: &[f64]) -> f64 {
    a.iter()
        .zip(b)
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max)
}

/// Fits both ways and reports the weight gap and the objective gap.
fn compare(label: &str, x: &Array2<f64>, y: &Array1<usize>, alpha: f64, tight: bool) {
    let data = Dataset::new(x.clone(), y.clone());
    let mut params = LogisticRegression::default().alpha(alpha);
    if tight {
        params = params.gradient_tolerance(1e-10).max_iterations(10_000);
    }
    let t = Instant::now();
    let lin = params.fit(&data);
    let t_lin = t.elapsed().as_secs_f64();
    let flat: Vec<f64> = x.iter().copied().collect();
    let yf: Vec<f64> = y.iter().map(|&v| v as f64).collect();
    let ours = Glm::new(Family::Logistic)
        .alpha(alpha)
        .fit(&flat, &yf, x.ncols());
    match (lin, ours) {
        (Ok(l), Ok(o)) => {
            let w_lin: Vec<f64> = std::iter::once(l.intercept())
                .chain(l.params().iter().copied())
                .collect();
            let f_lin = objective(x, y, w_lin[0], &w_lin[1..], alpha);
            let f_ours = objective(x, y, o.weights[0], &o.weights[1..], alpha);
            println!(
                "{label}: max |linfa - IRLS| = {:.1e}, objective {:.6} vs {:.6} ({:.1} ms)",
                max_diff(&w_lin, &o.weights),
                f_lin,
                f_ours,
                t_lin * 1e3
            );
        }
        (Ok(l), Err(e)) => {
            let w_max = l.params().iter().fold(0.0f64, |m, v| m.max(v.abs()));
            println!("{label}: linfa returned weights (largest |w| {w_max:.1}); logit-rs: {e}");
        }
        (Err(e), _) => println!("{label}: linfa error: {e}"),
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Breast cancer: 30 features and the target (1 = malignant).
    let rows = read_csv("../python/breast_cancer.csv")?;
    let raw = Array2::from_shape_fn((rows.len(), 30), |(i, j)| rows[i][j]);
    let y: Array1<usize> = rows.iter().map(|r| r[30] as usize).collect();
    let z = standardize(&raw);
    let three = z.select(ndarray::Axis(1), &[0, 1, 7]); // mean radius, texture, concave points

    println!("breast cancer, 569 tumours");
    compare(
        "  3 features, alpha 0, linfa defaults ",
        &three,
        &y,
        0.0,
        false,
    );
    compare(
        "  3 features, alpha 0, tight settings ",
        &three,
        &y,
        0.0,
        true,
    );
    compare("  30 standardized, alpha 1, defaults  ", &z, &y, 1.0, false);
    compare(
        "  30 raw features, alpha 1, defaults  ",
        &raw,
        &y,
        1.0,
        false,
    );
    compare(
        "  30 raw features, alpha 1, tight     ",
        &raw,
        &y,
        1.0,
        true,
    );
    compare("  30 standardized, alpha 0, defaults  ", &z, &y, 0.0, false);

    // Ten classes: the digits, against scikit-learn's probabilities.
    let train = read_csv("../python/digits_train.csv")?;
    let test = read_csv("../python/digits_test.csv")?;
    let to_xy = |rows: &[Vec<f64>]| {
        let x = Array2::from_shape_fn((rows.len(), 64), |(i, j)| rows[i][j]);
        let y: Array1<usize> = rows.iter().map(|r| r[64] as usize).collect();
        (x, y)
    };
    let (x_tr, y_tr) = to_xy(&train);
    let (x_te, y_te) = to_xy(&test);
    let reference: Vec<f64> = std::fs::read_to_string("../python/reference.csv")?
        .lines()
        .filter(|l| l.starts_with("digits_proba,"))
        .map(|l| l.rsplit(',').next().unwrap().parse())
        .collect::<Result<_, _>>()?;
    for (label, tight) in [("defaults", false), ("tight", true)] {
        let mut params = MultiLogisticRegression::default().alpha(1.0);
        if tight {
            params = params.gradient_tolerance(1e-10).max_iterations(10_000);
        }
        let t = Instant::now();
        let model = params.fit(&Dataset::new(x_tr.clone(), y_tr.clone()))?;
        let secs = t.elapsed().as_secs_f64();
        let probs = model.predict_probabilities(&x_te);
        let diff = max_diff(probs.as_slice().unwrap(), &reference);
        let acc = probs
            .rows()
            .into_iter()
            .zip(&y_te)
            .filter(|(r, y)| {
                let best = r
                    .iter()
                    .enumerate()
                    .fold((0, f64::MIN), |b, (k, &v)| if v > b.1 { (k, v) } else { b });
                best.0 == **y
            })
            .count() as f64
            / y_te.len() as f64;
        println!(
            "\ndigits, 10 classes, alpha 1, {label}: max |linfa - scikit-learn| probability {diff:.1e}, \
             test accuracy {acc:.4} ({:.0} ms)",
            secs * 1e3
        );
    }

    // Scale: the same 1,000,000 x 10 problem as logit-rs.
    let (n, p) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64
    };
    let w_true = [0.5, -1.0, 0.75, 0.0, 0.0, 0.25, 0.0, -0.5, 0.0, 0.1];
    let flat: Vec<f64> = (0..n * p).map(|_| 3.4 * (uniform() - 0.5)).collect();
    let yv: Vec<f64> = flat
        .chunks_exact(p)
        .map(|r| {
            let eta = -1.0 + r.iter().zip(&w_true).map(|(a, b)| a * b).sum::<f64>();
            f64::from(uniform() < Family::Logistic.mean(eta))
        })
        .collect();
    let t = Instant::now();
    let ours = Glm::new(Family::Logistic).fit(&flat, &yv, p)?;
    let t_ours = t.elapsed().as_secs_f64();
    let x = Array2::from_shape_vec((n, p), flat)?;
    let y: Array1<usize> = yv.iter().map(|&v| v as usize).collect();
    let data = Dataset::new(x, y);
    let t = Instant::now();
    let lin = LogisticRegression::default().alpha(0.0).fit(&data)?;
    let t_lin = t.elapsed().as_secs_f64();
    let w_lin: Vec<f64> = std::iter::once(lin.intercept())
        .chain(lin.params().iter().copied())
        .collect();
    println!("\n1,000,000 x 10, no penalty:");
    println!(
        "  logit-rs IRLS: {:.1} ms ({} passes)",
        t_ours * 1e3,
        ours.passes
    );
    println!(
        "  linfa-logistic L-BFGS, defaults: {:.1} ms; max |linfa - IRLS| = {:.1e}",
        t_lin * 1e3,
        max_diff(&w_lin, &ours.weights)
    );
    Ok(())
}
```

Output (the fourth of four runs):

```text
breast cancer, 569 tumours
  3 features, alpha 0, linfa defaults : max |linfa - IRLS| = 2.5e-6, objective 82.191667 vs 82.191667 (0.7 ms)
  3 features, alpha 0, tight settings : max |linfa - IRLS| = 1.5e-9, objective 82.191667 vs 82.191667 (0.5 ms)
  30 standardized, alpha 1, defaults  : max |linfa - IRLS| = 1.1e-5, objective 37.758946 vs 37.758946 (2.6 ms)
  30 raw features, alpha 1, defaults  : max |linfa - IRLS| = 2.8e1, objective 66.648622 vs 53.794611 (6.0 ms)
  30 raw features, alpha 1, tight     : max |linfa - IRLS| = 2.7e-4, objective 53.794611 vs 53.794611 (312.4 ms)
  30 standardized, alpha 0, defaults  : linfa returned weights (largest |w| 21.7); logit-rs: the classes are separated (after 30 iterations every point is fitted perfectly); the weights are infinite without a penalty

digits, 10 classes, alpha 1, defaults: max |linfa - scikit-learn| probability 2.1e-4, test accuracy 0.9711 (79 ms)

digits, 10 classes, alpha 1, tight: max |linfa - scikit-learn| probability 3.1e-8, test accuracy 0.9711 (276 ms)

1,000,000 x 10, no penalty:
  logit-rs IRLS: 505.2 ms (7 passes)
  linfa-logistic L-BFGS, defaults: 6528.5 ms; max |linfa - IRLS| = 8.4e-10
```

**Reading it.**

- **Same objective, same answers.** On standardized features linfa-logistic agrees with the IRLS fit to 2.5 × 10⁻⁶ at its defaults and to 1.5 × 10⁻⁹ with a tight tolerance, and its ten-class model agrees with scikit-learn's probabilities to 3.1 × 10⁻⁸ when tightened (2.1 × 10⁻⁴ at the defaults), with the same 97.1% test accuracy. The objective scaling is the same in all three libraries, as the formal setup said.
- **It stops silently.** On the raw, unscaled features with the defaults, linfa-logistic returns weights up to 28 away from the optimum, with a penalized objective of 66.65 instead of 53.79, and no error. linfa-logistic 0.9.0 runs L-BFGS for at most 100 iterations and returns the best point found without checking why it stopped. With a tight tolerance and 10,000 iterations it reaches the optimum (to 2.7 × 10⁻⁴ in the weights) but takes 307–407 ms across four runs instead of 6 ms. Standardize the features, and compare the objective with a tight fit once, before trusting the defaults.
- **It does not see separation.** On the 30 separable features without a penalty it returns finite weights (the largest 21.7), wherever its 100 iterations happened to stop; logit-rs reports the separation. A finite answer to a problem without one is the most dangerous kind of wrong answer.
- **Speed.** On a million rows, linfa-logistic's L-BFGS took 5.1–7.5 s across four runs against 0.47–0.51 s for IRLS (both answers agree to 8.4 × 10⁻¹⁰). With 11 parameters, a Newton step costs about as much as a gradient (one pass over the data), and Newton needs far fewer steps.

### Performance, measured honestly

One thread on a two-core Intel Xeon at 2.3 GHz (the same machine for every program), 1,000,000 rows × 10 features, the range over four runs of each program. The Rust programs time one call per run; `timings.py` takes the best of three calls per run, with BLAS limited to one thread. The Python data has normal features and the Rust data uniform ones, of about the same variance, so the two problems are alike but not identical.

| Task | Time |
| --- | --- |
| NumPy, one weighted pass XᵀWX | 61.5–93.7 ms |
| Rust (logit-rs), one IRLS pass | 63.5–74.7 ms |
| NumPy IRLS from scratch, 7 iterations | 684–855 ms |
| Rust (logit-rs) IRLS, 7 passes | 445–523 ms |
| scikit-learn `LogisticRegression(alpha=0.0)`, L-BFGS, 7 iterations | 452–539 ms |
| scikit-learn, `solver="newton-cholesky"`, 4 iterations | 633–759 ms |
| statsmodels `Logit` (Newton) | 1,191–1,484 ms |
| linfa-logistic, L-BFGS, defaults | 5,101–7,470 ms |

**Reading it.** Every method that uses the structure of the problem (one pass per step, a few steps) takes between 0.45 and 1.5 s, and the scalar Rust loop keeps pace with NumPy's vectorized pass. The cost is the passes over the data: 7 passes of about 65 ms explain the whole IRLS time. scikit-learn's L-BFGS with its default tolerance stopped after 7 iterations, 10⁻⁵ from the exact solution, which is plenty for prediction. linfa-logistic is about ten times slower. Its source shows why it might be: every evaluation of the loss or the gradient allocates new arrays as long as the data, and a line search may evaluate them several times per iteration; we did not profile it further.

## [L4] Theory and proofs

The derivations showed that the log loss is convex. Convex is not enough: the minimum may not exist. This layer settles when it does, what happens when it does not, how uncertain the estimate is when it does, and why the log loss is the right thing to minimize in the first place.

### 1. When the maximum-likelihood estimate exists

Write sᵢ = 2yᵢ − 1 ∈ {−1, +1}, so that the loss is L(w) = Σᵢ log(1 + e^(−sᵢxᵢᵀw)) and the *margin* of example i is sᵢxᵢᵀw. Albert and Anderson (1984) sorted every data set into exactly one of three patterns:

- **Complete separation:** some w has sᵢxᵢᵀw > 0 for every i; a hyperplane puts every example on its own side.
- **Quasi-complete separation:** some w ≠ 0 has sᵢxᵢᵀw ≥ 0 for every i, with equality for some; a 2 × 2 table with an empty cell is the classic case.
- **Overlap:** neither.

**Theorem.** The maximum-likelihood estimate exists if and only if the data overlap; if moreover X has full column rank, it is unique.

**Proof.** *Separation means no minimum.* If sᵢxᵢᵀv ≥ 0 for all i, then every term log(1 + e^(−c·sᵢxᵢᵀv)) is non-increasing in c, so L(w + cv) ≤ L(w) for every c ≥ 0. With complete separation, every term decreases strictly to 0, so the infimum 0 is never attained. With quasi-complete separation, the terms with sᵢxᵢᵀv > 0 decrease strictly along w + cv toward their limit, so again no finite point attains the infimum. *Overlap means a minimum.* For any direction v ≠ 0, overlap gives an i with sᵢxᵢᵀv < 0, and along w = cv that term grows like c·|xᵢᵀv| as c → ∞. So L grows without bound in every direction (it is *coercive*); a continuous coercive function attains its minimum. Uniqueness follows from strict convexity (derivations, part 3). ∎

The Poisson GLM has the same kind of theorem (Wedderburn, 1976): its estimate fails to exist when, for example, all the counts in a group defined by the features are zero.

### 2. Separation in real data, and what software does with it

Separation is not a curiosity of tiny data sets. With 569 tumours and 30 features, the breast-cancer data is completely separable, as a linear program in `separation.py` confirms.

```python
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
```

Output:

```text
30 features: a separating hyperplane exists: True
statsmodels Logit: LinAlgError: Singular matrix
scikit-learn alpha=0.0: 247 iterations, 0 warnings, largest |weight| 16,900.3, training log loss 2.46e-04
scikit-learn alpha=1.0: 19 iterations, 0 warnings, largest |weight| 1.3, training log loss 5.34e-02

40 separable points: max-margin solved True, margin 0.7514
  iteration      ||w||   training loss   angle to max-margin (degrees)
          1      0.986      1.769e-01       7.002
         10      2.065      4.493e-02       6.380
        100      3.710      7.788e-03       6.680
      1,000      5.856      1.100e-03       6.331
     10,000      8.394      1.325e-04       5.509
    100,000     11.168      1.454e-05       4.693
  1,000,000     14.065      1.524e-06       4.028
```

Three libraries, three behaviours. statsmodels' Newton iterations drive the weights out until the Hessian XᵀSX is numerically singular, and it stops with `LinAlgError: Singular matrix`. scikit-learn with `alpha=0.0` stops after 247 iterations, without a warning, at weights as large as 16,900: whatever its tolerance happened to accept. The Rust layer's linfa-logistic returned finite weights, and `logit-rs` reported the separation. Only the error messages are honest: the estimate does not exist. The fixes:

- **A penalty.** With α = 1 the loss is strictly convex and coercive (the penalty grows in every direction), so a unique minimum always exists: scikit-learn's default gives weights no larger than 1.3. This is the most common fix for prediction.
- **Firth's penalized likelihood.** Firth (1993) penalized the likelihood by the Jeffreys prior to remove first-order bias; Heinze and Schemper (2002) showed it also gives finite estimates under separation, which makes it the usual choice for inference on small data.
- **Fewer features, or more data.** Separation with 30 features and 569 examples says the model is rich enough to memorize the training set; the cross-validated penalty of the in-practice layer is the principled way out.

### 3. Where gradient descent goes when there is no minimum

Run plain gradient descent on separable data and it never stops: each step reduces the loss by moving the weights further out. But the direction of w converges. Soudry, Hoffer, Nacson, Gunasekar and Srebro (2018) proved that gradient descent on the unpenalized logistic loss with separable data converges in direction to the maximum-margin separator, the hard-margin support-vector machine of chapter [12.7](../07-svms-and-kernel-methods/README.md), and that it gets there very slowly: the norm grows like log t and the direction error shrinks only like 1 / log t. The second part of `separation.py` shows it on 40 points.

![On separable data the weights grow without bound, while. separation.csv from separation.py · 40 simulated points, 25 checkpoints from 1 to 1,000,000 iterations](images/3-on-separable-data-the-weights-grow.png)

*separation.csv from separation.py · 40 simulated points, 25 checkpoints from 1 to 1,000,000 iterations*

Over six orders of magnitude of iterations, ‖w‖ climbs from 0.99 to 14.07, by a nearly constant 2.5 to 2.9 per factor of 10 over the last three (the log t growth), while the training loss falls by close to a factor of 10 for each, and the angle to the max-margin direction falls only from 7.00° to 4.03°. That is the logarithmic rate of the theorem, and the reason this *implicit bias* of the optimizer matters for neural networks trained long past zero training error (the frontier layer).

### 4. How uncertain the estimate is

When the estimate exists and the model is right, maximum-likelihood theory gives its distribution for large n. With true weights w₀, the per-example Fisher information is the expected Hessian, I(w₀) = E\[p(1 − p) x xᵀ\], and

```math
\sqrt{n}\,(\hat{\mathbf{w}} - \mathbf{w}_0) \xrightarrow{d} \mathcal{N}\big(\mathbf{0},\; I(\mathbf{w}_0)^{-1}\big), \qquad \widehat{\mathop{\mathrm{Cov}}}(\hat{\mathbf{w}}) = (X^\top \hat{S} X)^{-1}
```

That is where the standard errors of `logistic.py` and `logit-rs` come from, and the Wald interval ŵⱼ ± 1.96 · seⱼ, or exp of it for an odds ratio. Three cautions:

- **Wald tests misbehave near separation.** As an estimate moves far from 0 the Wald statistic ŵ/se can *decrease*, because the standard error grows faster than the estimate (Hauck and Donner, 1977). Likelihood-ratio tests and profile-likelihood intervals, which use the change in deviance, do not have this problem and are better in small samples.
- **The worked example is small.** Its odds-ratio interval, 0.81 to 44.35, is a large-sample approximation applied to 20 students; exact or profile-likelihood intervals would differ.
- **A wrong variance.** If the mean is right but the variance is not (the overdispersed Poisson counts of the Python layer), the estimate is still consistent, but its covariance is the *sandwich* A⁻¹BA⁻¹, with A = XᵀWX and B = Σᵢ (yᵢ − μᵢ)²xᵢxᵢᵀ, instead of A⁻¹. This is the quasi-likelihood view of Wedderburn (1974), and why the robust standard errors in `poisson.py` were about √6.28 times the model's.

### 5. Why log loss: proper scoring rules

Suppose the true probability of a 1 is q and you report p. Your expected log loss is

```math
S(p; q) = -q \log p - (1 - q)\log(1 - p), \qquad \frac{\partial S}{\partial p} = -\frac{q}{p} + \frac{1 - q}{1 - p} = 0 \iff p = q
```

and the second derivative q/p² + (1 − q)/(1 − p)² is positive, so the unique best report is the truth: the log loss is a *strictly proper scoring rule*. So is the Brier score, (y − p)², whose expected value q(1 − p)² + (1 − q)p² is minimized at p = q. Accuracy is not: any p on the right side of 0.5 scores the same, so it cannot reward honest probabilities. Gneiting and Raftery (2007) develop the general theory. This is why the in-practice layer tunes the penalty on log loss, and why log loss (cross-entropy) is the training loss of almost every probabilistic classifier.

### 6. Calibration on the training data, for free

The score equations Xᵀ(y − p) = 0 say that for every column of X, the fitted probabilities and the outcomes have the same weighted sum. With the intercept column, the average prediction equals the observed rate (212 of 569 in `logistic.py`). With a 0/1 feature, the prediction matches the observed rate within each of its groups (exactly 0.8 and 0.4 in the worked example). Logistic regression is therefore calibrated *in the large* and along each of its features, on its training data, whatever the truth. It is not guaranteed to be calibrated within every range of predicted probabilities, or on new data, which is why the in-practice layer checks it out of sample.

## [L4] At scale and in production

Logistic regression runs some of the largest machine-learning systems ever built, because it is cheap to train, trivial to serve, and its probabilities can be monitored. Scaling it is about one question: how many passes over the data does the solver need, and what does each pass cost?

### Many rows, few features: a few streaming passes

Unlike linear regression, logistic regression has no fixed sufficient statistics: the weights p(1 − p) in XᵀSX change with w, so the data cannot be summarized once. But each Newton step needs only the two sums H = XᵀSX and g = Xᵀ(y − p) at the current w, and those are sums over rows. So:

- **Stream.** Each IRLS iteration is one pass over the data with O(p²) memory, as `logit-rs` does: 7 passes of 63.5–74.7 ms each for a million rows and 10 features.
- **Distribute.** Each worker accumulates H and g over its shard, the coordinator adds them and solves the (p + 1)-sized system, and broadcasts the new w. One Newton step is one round of communication, and quadratic convergence means few rounds.
- **Start well.** Starting at the intercept-only fit (logit of the base rate), as `logit-rs` does, or at the previous day's model, cuts the number of passes.

### Many features: first-order and online methods

With p in the millions (one-hot categories, words, crossed features), a p × p Hessian is out of the question. The tools change:

- **Quasi-Newton and truncated Newton.** L-BFGS keeps a few vectors instead of the Hessian; Newton-CG uses Hessian-vector products Xᵀ(S(Xv)), which cost one pass each. scikit-learn's `lbfgs`, `newton-cg` and, for more features than rows, the new `newton-cd` solvers live here.
- **Stochastic and online learning.** Stochastic gradient descent updates w after each example or mini-batch, so it can learn from a stream that never ends. Google's ad click-through system (McMahan and colleagues, 2013) used regularized logistic regression trained online by FTRL-Proximal, with a learning rate per coordinate and L1 regularization to keep the model sparse over billions of features.
- **Feature hashing.** Instead of keeping a dictionary from feature names to columns, hash each name into one of m buckets (with a random sign, so collisions cancel on average). Memory is fixed at m weights whatever new categories appear, and the vectors stay sparse (Weinberger and colleagues, 2009); scikit-learn's `FeatureHasher` implements it.
- **Downsampling.** When positives are rare, keeping all of them and a fraction r of the negatives cuts the data with little loss of information; add log r to the intercept to correct the probabilities (the in-practice layer).

### Many classes

The softmax costs O(K) per example in both the forward computation and the gradient. With tens of classes that is nothing; with a vocabulary of 100,000 words it dominates, which is why language models use tricks such as sampled or hierarchical softmax in training (Parts XIV and XVI).

### Counts and rates in production

Poisson and related GLMs model counts per unit of exposure: claims per policy-year, visits per person-year, failures per machine-hour. The exposure enters as the offset log tᵢ, and prediction for a new unit with exposure t is t · e^(xᵀw). The dispersion check of the Python layer is worth automating: a dispersion that drifts up is often the first sign that the population has changed.

### Serving and monitoring

- **Serving is a dot product and a sigmoid.** A model is the weights, the intercept, the feature preprocessing (scales, encodings, hash seed) and, separately, the decision threshold. Keep the threshold in configuration, not in the model: it encodes costs, which change more often than the data.
- **Compute stably.** Use σ(z) = e^z/(1 + e^z) for z < 0 and log1p (or logaddexp) for the loss, as `logistic.py` and `logit-rs` do. A naive 1/(1 + e^(−z)) overflows in e^(−z) for z below about −709 in double precision, and log p or log(1 − p) of a probability that has rounded to 0 or 1 is −∞.
- **Monitor calibration, not only accuracy.** Track the mean predicted probability against the observed rate (calibration in the large), a reliability table by bucket, and the log loss over time. A shift in the base rate moves only the intercept (the derivations layer), so it can be fixed by refitting one parameter on recent data, or by the EM procedure of Saerens, Latinne and Decaestecker (2002) when the new rate is unknown; a change in the reliability curve's slope needs a full refit or a recalibration such as Platt scaling.
- **Log the probabilities.** Store the predicted probability with every decision, not only the decision: without it, calibration cannot be checked later and thresholds cannot be re-tuned.

## [L5] Architecture and trade-offs

Logistic regression is rarely the most accurate model available. It is often the right one anyway, and it is almost always the right first one. This layer is about when to stop at it, what to move to, and how to pick a GLM for a target that is not a yes/no.

### Logistic regression against the alternatives

| Model | Probabilities | Boundary | Strengths | Weaknesses |
| --- | --- | --- | --- | --- |
| Logistic regression | Calibrated by construction (in the large) | Linear in the features | Fast, stable, interpretable, inference, huge sparse data | Misses interactions and curves unless engineered |
| Naive Bayes (12.6) | Pushed toward 0 and 1 | Linear for discrete features; quadratic for Gaussian features with class-specific variances | Trains in one pass; good with little data | Independence assumption distorts probabilities |
| Linear discriminant analysis (12.6) | From Gaussian class models | Linear | Efficient when its Gaussian assumption holds | Sensitive to outliers and non-Gaussian features |
| Support-vector machine (12.7) | None natively (Platt scaling) | Linear or kernel | Margins, kernels | Probabilities need a second model |
| Gradient-boosted trees (12.9) | Often good, worth checking | Nonlinear, interactions | Often the most accurate on tabular data | Less interpretable; can be miscalibrated |
| Neural networks (Part XIII) | Often overconfident (the frontier layer) | Nonlinear | Images, text, sound, learned features | Data- and compute-hungry |

Ng and Jordan (2001) compared logistic regression with naive Bayes, its generative twin, and found two regimes: logistic regression has the lower error with enough data, but naive Bayes approaches its own (higher) limit faster, so with little data it can win. The two models fit the same family of boundaries; they differ in how they spend the data.

### When logistic regression is the right final model

- **The log-odds are roughly additive in well-chosen features.** Check by comparing with gradient-boosted trees under cross-validated log loss; if the gap is small, the simpler model wins on every other count.
- **You need to explain or defend each prediction.** Weights and odds ratios, with standard errors, are an explanation that a regulator, a clinician or a court can follow.
- **You need calibrated probabilities without a second step.** Its score equations give calibration in the large for free.
- **The data is enormous and sparse.** Online logistic regression with hashing is hard to beat for cost per prediction.
- **It is a baseline.** Any more complex model should beat a tuned logistic regression on log loss before it is adopted.

### Extending it without leaving the family

The model is linear in its features, not in the raw inputs, so most of its limits can be lifted by feature engineering: splines or bins for a nonlinear effect of one variable, products for interactions that domain knowledge suggests, one-hot or target encodings for categories (chapter [12.1](../01-linear-regression/README.md)'s in-practice layer). With many such features, the penalties of chapter [12.2](../02-regularization/README.md) keep the model stable. Beyond that, a generalized additive model fits a smooth curve per feature on the logit scale, and gradient boosting with a log loss is, in a precise sense, logistic regression on features it builds itself.

### Choosing a GLM for the target

| Target | Family and link | Notes |
| --- | --- | --- |
| Yes/no | Binomial, logit | Probit if a latent normal threshold is the story; complementary log-log for an event within an exposure period |
| Proportion of n trials | Binomial with n trials, logit | Weights the proportion by its n |
| One of K unordered classes | Multinomial, softmax | Or one-vs-rest binary models |
| Ordered categories (ratings) | Ordinal logistic (proportional odds) | statsmodels `OrderedModel` |
| Counts | Poisson, log, with an exposure offset | Check dispersion; negative binomial or quasi-Poisson if it exceeds 1 |
| Counts with many extra zeros | Zero-inflated or hurdle models | When the zeros come from a separate process |
| Positive, skewed amounts | Gamma, log | Variance grows with the square of the mean |
| Amounts with exact zeros (insurance losses) | Tweedie (compound Poisson–gamma), log | scikit-learn `TweedieRegressor` |
| Unbounded, symmetric | Gaussian, identity | Chapter [12.1](../01-linear-regression/README.md) |

The log link appears everywhere for a reason: it makes effects multiplicative (rate ratios), keeps means positive, and lets an exposure enter as an offset.

### Engineering choices

- **Training and serving are different problems** (as in chapter [12.2](../02-regularization/README.md)). Fit in Python with statsmodels or scikit-learn; serve the weights in any language. A Rust service needs no ML library to compute a sigmoid of a dot product.
- **Library or your own solver?** Use a library, with two exceptions this chapter met: data that must be streamed or sharded (IRLS on sums is a few dozen lines), and a library whose failure modes you cannot accept. linfa-logistic 0.9.0 silently returns unconverged or non-existent estimates; if you use it, standardize the features, set a tight tolerance and a generous iteration limit, and check the objective against a second solver once.

## [L6] Frontier

Logistic regression is seventy years old, yet its pieces sit inside almost every modern model: the softmax output layer, the cross-entropy loss, calibration methods, linear probes. And the old theory itself is being rewritten for the regime where features are about as many as examples.

### Every classifier network ends in a softmax regression

A neural network classifier is a feature extractor followed by exactly the model of this chapter: its last layer computes one score per class (the *logits*, a name that goes back to Berkson's logit of 1944), the softmax turns them into probabilities, and training minimizes the multiclass cross-entropy, the loss of the formal setup. A language model predicting the next token is a softmax regression over its vocabulary, on features the rest of the network computes. Everything in the derivations about the gradient (prediction minus truth, times the features) is the signal that backpropagation (Part XIII) carries into the network.

### Calibration of deep networks: temperature scaling

Logistic regression is calibrated on its training data by its score equations. Deep networks have no such guarantee: Guo, Pleiss, Sun and Weinberger (2017) found that modern networks, unlike those of a decade earlier, are poorly calibrated, typically overconfident, with depth, width, weight decay and batch normalization among the factors that matter. Their remedy is a one-parameter logistic regression on the network's own output: divide all logits by a *temperature* T, fitted by minimizing the log loss on held-out data. T > 1 softens overconfident probabilities without changing any prediction, since dividing all logits by the same T never changes which is largest. It is a special case of Platt scaling (Platt, 2000), which fits a·score + b by logistic regression; the in-practice layer's intercept shift is the other special case.

Large language models raise the same question at a larger scale. Kadavath and colleagues (2022) found that large models are well calibrated on a diverse array of multiple-choice questions when the questions are formatted appropriately, with calibration improving with model size and few-shot prompting, and that models can be trained to predict whether they know the answer to a question. How calibration survives fine-tuning, and how to measure it for open-ended answers, are active research questions.

### Implicit bias: why training past zero error helps

The theory layer showed that on separable data, gradient descent on the unpenalized logistic loss converges in direction to the maximum-margin separator, slowly (Soudry and colleagues, 2018). The same paper extends the result to other losses with an infimum at infinity, to the multiclass cross-entropy, and to training one weight layer of a deep network in a restricted setting. It helps explain an observation of deep learning practice: continuing to train after the training error reaches zero, and even while the validation loss rises, can still improve the classifier. The optimizer, not an explicit penalty, chooses among the infinitely many solutions, the same theme as the implicit regularization of chapter [12.2](../02-regularization/README.md)'s frontier.

### Logistic regression as a measuring instrument

Alain and Bengio (2016) proposed *linear classifier probes*: freeze a trained network, take the features of one layer, and fit a linear classifier, a softmax regression, to predict the classes from them. The probe changes nothing in the network; it measures how linearly decodable the information is at that depth. They found that linear separability increases monotonically with depth. Probes have since become a common tool for asking what the internal representations of language models encode, with the caveat that a probe that succeeds shows the information is present, not that the network uses it.

### Contrastive learning is softmax regression over pairs

CLIP (Radford and colleagues, 2021) learned image and text representations from 400 million image–caption pairs by a simple task: given a batch of images and captions, predict which caption goes with which image. The scores are the similarities between every image and every caption; a softmax over each row turns them into probabilities, and the loss is the cross-entropy of picking the true pair. Many self-supervised methods share this form: a classification problem whose classes are the other examples in the batch.

### When the class balance changes: label shift

The derivations showed that the class prior lives in the intercept. If the prior changes between training and deployment while the class-conditional features do not (*label shift*), the posterior can be corrected without refitting the model; Saerens, Latinne and Decaestecker (2002) gave an EM procedure that also estimates the new prior from unlabelled data. Detecting which kind of shift has happened (labels, features or the relation between them) is an open problem for deployed models.

### Classical theory, revised for many features

The asymptotics of the theory layer assume that p is fixed while n grows. When p and n grow together in a fixed ratio, Sur and Candès (2019) proved that the maximum-likelihood estimate is biased, its variability is far greater than the classical standard errors say, and the likelihood-ratio statistic is not χ²-distributed, so the p-values that software prints are wrong. Their theory gives corrected inference that depends on the true coefficients only through a single signal-strength scalar. Whenever p/n is not small, as with many one-hot features or measurements per patient, the classical output should not be taken at face value.

## Summary

Logistic regression passes a linear score through the sigmoid to predict a probability, and is fitted by maximizing the likelihood, which is minimizing the log loss. Its weights are log odds ratios. The softmax extends it to many classes, and the same recipe (a linear predictor, a link, an exponential-family distribution) gives the generalized linear models, fitted by one algorithm, iteratively reweighted least squares.

### Key results

- The model is logit p = xᵀw; each weight is the change in log-odds per unit of its feature, and e^w is an odds ratio. Its largest effect on the probability is w/4, at p = 0.5.
- The log loss is convex with gradient Xᵀ(p − y) and Hessian XᵀSX, S = diag(p(1 − p)); with full-rank X the minimizer is unique when it exists.
- Newton's method is IRLS: weighted least squares on the working response z = η + (y − p)/(p(1 − p)) with weights p(1 − p). It converges quadratically, in a handful of passes over the data.
- Every canonical GLM has score equations Xᵀ(y − μ) = 0 and IRLS weights V(μ); with an intercept, fitted means add up to the observed total (calibration in the large).
- The maximum-likelihood estimate exists if and only if the classes overlap; with separation the weights run to infinity, and software may fail loudly, quietly or not at all. A penalty, Firth's method or fewer features fix it.
- On separable data, gradient descent converges in direction to the maximum-margin separator, at a logarithmic rate.
- Standard errors come from (XᵀSX)⁻¹; prefer likelihood-ratio tests near separation, and sandwich errors when the variance is wrong (overdispersed counts).
- Log loss and the Brier score are strictly proper; accuracy is not. Tune and compare on log loss.
- The class balance lives in the intercept: class weights and undersampling shift every logit by a constant, which can be undone; thresholds should come from costs, t = c\_FP / (c\_FP + c\_FN).
- For counts, Poisson regression with a log link and an exposure offset; check the dispersion, and move to the negative binomial when it is well above 1.

### Formula sheet

```math
\begin{aligned}
&\text{Model:} && p = \sigma(\mathbf{x}^\top\mathbf{w}) = \frac{1}{1 + e^{-\mathbf{x}^\top\mathbf{w}}}, \qquad \log\frac{p}{1 - p} = \mathbf{x}^\top\mathbf{w}, \qquad \sigma'(z) = \sigma(z)(1 - \sigma(z)) \\
&\text{Log loss:} && L(\mathbf{w}) = \sum_i \big[\log(1 + e^{\eta_i}) - y_i\eta_i\big] = -\sum_i \big[y_i \log p_i + (1 - y_i)\log(1 - p_i)\big] \\
&\text{Gradient, Hessian:} && \nabla L = X^\top(\mathbf{p} - \mathbf{y}), \qquad \nabla^2 L = X^\top S X, \quad S = \mathop{\mathrm{diag}}(p_i(1 - p_i)) \\
&\text{IRLS step:} && \mathbf{w}_{\text{new}} = (X^\top W X)^{-1} X^\top W \mathbf{z}, \qquad z_i = \eta_i + (y_i - \mu_i)\, g'(\mu_i), \qquad W_{ii} = \frac{1}{V(\mu_i)\, g'(\mu_i)^2} \\
&\text{Softmax:} && p_{ik} = \frac{e^{\mathbf{x}_i^\top \mathbf{w}_k}}{\sum_j e^{\mathbf{x}_i^\top \mathbf{w}_j}}, \qquad \nabla_{\mathbf{w}_k} L = \sum_i (p_{ik} - y_{ik})\,\mathbf{x}_i \\
&\text{Poisson:} && \mu = t\, e^{\mathbf{x}^\top\mathbf{w}} \;(\text{offset } \log t), \qquad \hat\phi = \frac{1}{n - p}\sum_i \frac{(y_i - \hat\mu_i)^2}{\hat\mu_i} \\
&\text{Inference:} && \widehat{\mathop{\mathrm{Cov}}}(\hat{\mathbf{w}}) = (X^\top \hat S X)^{-1}, \qquad \text{odds-ratio CI: } \exp(\hat w_j \pm 1.96\,\mathrm{se}_j) \\
&\text{Decisions:} && t^* = \frac{c_{FP}}{c_{FP} + c_{FN}}; \qquad \text{undersampled negatives (rate } r\text{): } \hat w_0 \leftarrow \hat w_0 + \log r
\end{aligned}
```

### Glossary

| Term | Meaning |
| --- | --- |
| Sigmoid (logistic function) | σ(z) = 1/(1 + e^(−z)), mapping any score to a probability |
| Odds | p/(1 − p); odds of 4 means 4 to 1 |
| Logit, log-odds | log(p/(1 − p)), the inverse of the sigmoid; in neural networks, *logits* are the scores before the softmax |
| Odds ratio | The factor by which the odds change, e^w per unit of a feature |
| Log loss, cross-entropy | The negative log-likelihood of a probabilistic classifier |
| Softmax | The map from K scores to K probabilities that add up to 1 |
| Link function | The function g with g(mean) = linear predictor |
| Canonical link | The link that makes the natural parameter of the family equal the linear predictor |
| IRLS | Iteratively reweighted least squares: Newton's method (Fisher scoring) for GLMs |
| Working response | The linearized target zᵢ = ηᵢ + (yᵢ − μᵢ) g′(μᵢ) of each IRLS step |
| Deviance | Twice the log-likelihood gap to the saturated model; the GLM's sum of squares |
| Separation | A hyperplane splits the classes perfectly; the MLE does not exist |
| Dispersion | The ratio of the actual to the model's variance; above 1 is overdispersion |
| Calibration | Predicted probabilities that match observed frequencies |
| Proper scoring rule | A score whose expected value is best when you report the true probability |
| Offset | A term in the linear predictor with its weight fixed at 1, such as log exposure |

### Cheat sheet

| Question | Default answer |
| --- | --- |
| Which tool? | statsmodels `Logit`/`GLM` for inference; scikit-learn `LogisticRegressionCV` in a `Pipeline` for prediction |
| Which penalty? | L2, tuned by cross-validated log loss; `alpha=0.0` only for inference with overlapping classes |
| What to report? | Log loss and Brier against a base-rate model, ROC AUC, and the confusion matrix at the threshold you will use |
| Which threshold? | c\_FP / (c\_FP + c\_FN), from the costs of the two errors |
| Imbalanced classes? | Keep the data, move the threshold; if you reweight or undersample, shift the intercept back |
| Red flags? | Huge weights or standard errors, a convergence warning, perfect training accuracy (separation); Pearson dispersion well above 1 for counts |
| Probabilities from another model? | Recalibrate with Platt scaling, isotonic regression or temperature scaling on held-out data |
| Counts? | Poisson GLM with a log link and an exposure offset; negative binomial if overdispersed |

## Exercises

Eighteen exercises, two to four per level. Do the ones at your level and one level above; answer sketches for selected exercises follow the list. The numbers in the sketches come from `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. A model gives a probability of 0.8 that a customer will buy. What are the odds and the log-odds? If a change in one feature raises the log-odds by 1, what is the new probability?
2. In a heart-disease model the weight on "smoker" is 0.7. A colleague writes "smoking doubles the risk". Is that right? What does the answer depend on?
3. Why is accuracy a poor quantity to tune a logistic regression on, and what should you use instead?

**L2: computing**

4. In a trial, 15 of 20 treated patients recover and 9 of 20 controls do. By hand, fit the logistic regression of recovery on treatment: the intercept, the slope, the odds ratio, the slope's standard error from √(1/a + 1/b + 1/c + 1/d), and a 95% confidence interval for the odds ratio. Check with statsmodels.
5. Shop A records 12 complaints in 30 days, shop B 20 in 40 days. Fit the Poisson regression of complaints on a shop-B indicator with log(days) as the offset, by hand, and give the rate ratio. Check with statsmodels.
6. In `practice_pipeline.py`, a missed cancer costs 10 false alarms. Change it to 20. What is the new threshold, and can the number of missed cancers on the test set go up?

**L3: deriving**

7. Derive the score equations of probit regression, p = Φ(xᵀw), and show that they are not Xᵀ(y − p) = 0. Which property of logistic regression is lost?
8. Show that, with an intercept, the maximum-likelihood fit satisfies Σp̂ᵢ = Σyᵢ, and that with one binary feature the fitted probability in each group equals that group's observed rate.
9. Derive the IRLS working response and weights for Poisson regression with the log link, and show that the IRLS step is a Newton step.
10. You keep every positive and a random fraction r of the negatives. Show that the log-odds in the sample equal the population log-odds minus log r, so that adding log r to the fitted intercept recovers the population probabilities.

**L4: proving**

11. Using labels ±1, suppose some w\* has yᵢxᵢᵀw\* > 0 for every i. Prove that the log loss has infimum 0 and no minimizer, and that every gradient-descent iterate is finite while its norm goes to infinity.
12. For y \~ Bernoulli(q), prove that the expected log loss of a forecast p is uniquely minimized at p = q. Prove the same for the Brier score, and show that the expected 0–1 loss of the rule "predict 1 when p > 0.5" is not.
13. Show that adding the same vector to every class's weights leaves the softmax probabilities unchanged, and that an L2-penalized solution has the weights of each feature summing to zero across classes. Check against the output of `softmax.py`.

**L5: designing**

14. A card issuer sees 50 million transactions a day, about 1 in 1,000 fraudulent. A missed fraud costs $500 on average and a manual review $5. Design the training data, the model, the decision threshold and the monitoring.
15. An insurer needs the expected yearly claim cost of each policy for pricing. Most policies have no claim, and claims vary widely in size. Design the model, and say how you would check it before it sets prices.
16. A bank must explain every credit decision to the applicant and the regulator. A gradient-boosted model beats your logistic regression by 0.004 in ROC AUC on validation data. Which do you deploy, and what evidence would change your mind?

**L6: researching**

17. Fit a softmax regression and a small neural network to the digits data. On a held-out split, fit a temperature for each, and compare log loss and reliability before and after. Which model needs the correction more? Relate the answer to Guo and colleagues (2017).
18. Simulate logistic regression with n = 1,000 rows of Gaussian features and p = 50, 100 and 200 features, half of them with nonzero weights. Compare the average ratio of estimate to truth, and the classical standard errors with the spread over repeated samples. Compare with the predictions of Sur and Candès (2019).

### Answer sketches

**1.** Odds 0.8/0.2 = 4, log-odds log 4 = 1.386. Adding 1 gives 2.386, and σ(2.386) = 0.916.

**2.** Not in general. e^0.7 = 2.01 multiplies the *odds*. The risk ratio depends on the baseline: from a baseline risk of 0.5 the risk goes to 0.668 (ratio 1.34), from 0.2 to 0.335 (1.67), and from 0.01 to 0.0199 (1.99). Only for rare outcomes is the odds ratio close to the risk ratio.

**4.** Odds 15/5 = 3 and 9/11 = 0.818, odds ratio 3.67. Intercept log(9/11) = −0.2007, slope log 3.67 = 1.2993, standard error 0.6846, and the 95% interval for the odds ratio runs from 0.96 to 14.03, so this small trial cannot rule out no effect. statsmodels gives the same three numbers.

**5.** Rates 12/30 = 0.40 and 20/40 = 0.50 a day, rate ratio 1.25. The intercept is log 0.4 = −0.9163 and the slope log 1.25 = 0.2231, exactly what statsmodels returns. With two groups and two weights, the fitted rates equal the observed ones.

**6.** t = 1/(1 + 20) = 0.048, down from 0.091. A lower threshold flags every case the old one flagged and possibly more, so the number of missed cancers can only stay the same or fall; the false alarms can only stay the same or rise.

**8.** The score equation for the intercept is Σ(yᵢ − p̂ᵢ) = 0. With features (1, x) and x binary, the score equations for the intercept and the slope together say Σ over each group of (yᵢ − p̂ᵢ) = 0, and p̂ is constant within a group, so p̂ is the group's observed rate, as in the worked example (0.8 and 0.4).

**10.** By Bayes' rule, sampling negatives at rate r multiplies the odds of a positive in the sample by 1/r for every x, so logit\_sample(x) = logit\_pop(x) − log r. Only the intercept absorbs this; add log r back.

**11.** For w = t·w\* the loss Σlog(1 + e^(−t·yᵢxᵢᵀw\*)) goes to 0 as t → ∞, so the infimum is 0. Every term is positive at every finite w, so no w attains it. Each gradient step is finite. The loss is convex and smooth, so with a small enough step it decreases to its infimum 0; if the norms stayed bounded, a limit point would have loss 0, which no finite w has.

**13.** Adding v to every wₖ multiplies numerator and denominator by e^(xᵀv). With the penalty, replacing each wₖ by wₖ − w̄ keeps the fit and lowers Σ‖wₖ‖², so the optimum has Σₖwₖ = 0. `softmax.py` reports the weights of every pixel summing to at most 1.7e-14; the unpenalized intercepts sum to −8.0e-14 because its minimum-norm Newton steps never move along the direction that changes their sum.

**14.** Threshold t = 5/(5 + 500) = 0.0099: review everything above about 1%. Train on all 50,000 daily frauds and 1% of the 49.95 million legitimate transactions (499,500 a day), and add log 0.01 = −4.605 to the intercept. Train online or daily with hashed features, and monitor the mean predicted probability against the confirmed fraud rate, which arrives with a delay, and the review load. Keep the threshold in configuration: it changes when review costs change.

## Interview questions

Typical questions at each level, with the core of a strong answer. Interviewers usually care less about the formulas than about whether you know what the model's probabilities mean and when they mislead.

### L2: junior

**Why not fit linear regression to a yes/no outcome?** Its predictions can fall below 0 or above 1, and it assumes a feature moves the probability by the same amount everywhere, which cannot hold near 0 and 1. Logistic regression makes the log-odds linear instead, so the probability stays between 0 and 1 and changes fastest in the middle.

**How do you interpret a logistic regression weight?** As the change in log-odds per unit of the feature, holding the others fixed; e^w is the odds ratio. It is not a change in probability: on the probability scale the effect depends on where you start, and is at most w/4. With standardized features, "per unit" means per standard deviation.

**What does logistic regression minimize, and why not squared error?** The log loss, which is the negative log-likelihood of a Bernoulli model. It is convex in the weights, so there is one minimum and fast solvers find it, and it punishes confident wrong answers heavily. Squared error on the sigmoid is not convex, and its gradient vanishes exactly when a prediction is confidently wrong.

### L3: mid-level

**1% of your examples are positive and the model is 99% accurate. What is wrong?** Probably nothing is learned: predicting "no" for everyone is 99% accurate. Compare log loss and the Brier score with a model that predicts the base rate, look at precision and recall at the threshold you will use, and set that threshold from the costs of the two errors. Reweighting or undersampling only shifts the intercept, so if you use them, shift it back.

**You get a convergence warning and some huge weights. What do you check?** Feature scales first: unscaled features slow every solver (on the breast-cancer data, 100 iterations and a warning raw, 19 standardized). Then separation: a feature or combination that splits the classes perfectly sends weights to infinity, and only a penalty, Firth's method or a different feature set fixes it. Then near-duplicate features, which make the weights unstable.

**How do you check that predicted probabilities can be trusted?** A reliability table or diagram on held-out data: bin the predictions and compare the mean prediction with the observed rate in each bin. Check the overall mean too. If they disagree, recalibrate on held-out data with Platt scaling, isotonic regression, or an intercept shift for a change of base rate.

**Softmax or one-vs-rest for many classes?** Softmax fits one model whose probabilities add up to 1, and is the default. One-vs-rest fits K binary models whose probabilities must be renormalized; it suits labels that are not mutually exclusive, where each label really is its own yes/no question.

### L4: senior

**Why is logistic regression convex, and how is it solved?** The Hessian of the log loss is XᵀSX with S = diag(p(1 − p)), positive semidefinite. Newton's method on it is IRLS: weighted least squares on a working response, converging quadratically, in five to ten iterations in this chapter's examples, when p is small. For large p, L-BFGS or Newton-CG; for streams, SGD.

**When does the maximum-likelihood estimate not exist, and what do you do?** Under complete or quasi-complete separation (Albert and Anderson, 1984): the likelihood keeps increasing as the weights grow. Symptoms are enormous weights and standard errors, or a solver that stops wherever its tolerance says. Use an L2 penalty, Firth's penalized likelihood if you need inference, or rethink the features; never report the raw estimates.

**When are Wald tests and standard errors unreliable?** Near separation, where the Wald statistic can even shrink as the effect grows (the Hauck–Donner effect); in small samples; when the variance is misspecified, such as overdispersed counts, which needs sandwich errors or a dispersion parameter; and when p/n is not small, where the classical theory itself fails (Sur and Candès, 2019). Prefer likelihood-ratio tests and profile intervals.

### L5: staff and architect

**Design click-through prediction for billions of impressions a day.** Logistic regression trained online with FTRL-Proximal, per-coordinate learning rates and L1 for sparsity, on hashed crossed features; negatives downsampled with an intercept correction; probabilities used directly in the auction, so calibration is monitored by segment and corrected continuously. Serving is a sparse dot product in microseconds.

**The positive rate in production moved from 5% to 8%. What do you do?** Find out what changed. If only the base rate shifted, refit the intercept on recent labelled data, or estimate the new prior without labels by the EM procedure of Saerens and colleagues (2002). If the reliability curve's slope or the ranking also changed, the relation between features and outcome has moved, and the model needs retraining. Alert on calibration, not only on accuracy.

**When would you ship logistic regression instead of gradient boosting?** When the log-loss gap on validation data is small; when every decision must be explained or audited; when the data are huge and sparse; when probabilities must be calibrated without a second model; or when latency and cost dominate. Ship boosting when interactions matter and the gain is material, and recalibrate it. Either way, the logistic model is the baseline the other must beat.

## Further reading

One recommendation per need, ordered by level. The papers behind the theory and frontier layers are named where they are used.

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James, Witten, Hastie, Tibshirani and Taylor, [*An Introduction to Statistical Learning, with Applications in Python*](https://statlearning.com), chapter 4 | Logistic and multinomial regression, generative classifiers and Poisson regression, gently, with Python labs; free PDF from the authors |
| L2 | scikit-learn user guide, [Logistic regression](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression) and [Probability calibration](https://scikit-learn.org/stable/modules/calibration.html) | The current API, solvers and penalties, and how to check and repair calibration |
| L2–L3 | Hosmer, Lemeshow and Sturdivant, *Applied Logistic Regression*, 3rd edition (Wiley, 2013) | Building, interpreting and checking logistic models in applied work, with many health-science examples |
| L3 | Murphy, [*Probabilistic Machine Learning: An Introduction*](https://probml.github.io/pml-book/book1.html), chapters 10 and 12 | Logistic and softmax regression and GLMs from the machine-learning side, with optimization and Bayesian views; free PDF |
| L3–L4 | Agresti, [*Foundations of Linear and Generalized Linear Models*](https://users.stat.ufl.edu/~aa/glm/glm.html) (Wiley, 2015) | The theory of GLMs in one place: exponential families, IRLS, deviance, inference, overdispersion and quasi-likelihood |
| L4 | McCullagh and Nelder, *Generalized Linear Models*, 2nd edition (Chapman & Hall, 1989) | The classic reference, by one of the two people who unified these models in 1972 |
| L4–L5 | Gneiting and Raftery (2007), "Strictly proper scoring rules, prediction, and estimation" | Why log loss and the Brier score, and how to judge probability forecasts |
| L5 | Niculescu-Mizil and Caruana (2005), "Predicting good probabilities with supervised learning", and McMahan and colleagues (2013), "Ad click prediction: a view from the trenches" | Which models give calibrated probabilities and how to fix the others; and logistic regression run at web scale |
| L6 | The papers named in the Frontier layer | Temperature scaling, calibration of language models, implicit bias, linear probes, contrastive learning, label shift and high-dimensional inference |

**Companion code.** Every listing in this chapter, plus the scripts behind its charts, timings and exercise answers, is in the chapter's [code bundle](code/): a `python/` folder and two Rust crates (`logit-rs`, dependency-free, and `logit-ext` for the linfa-logistic comparison).

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.2 Regularization](../02-regularization/README.md) · [12.4 Evaluation and metrics →](../04-evaluation-and-metrics/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
