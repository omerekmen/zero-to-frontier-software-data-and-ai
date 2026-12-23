# 12.5 Statistical learning theory

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) · [12.6 k-NN and naive Bayes →](../06-k-nn-and-naive-bayes/README.md) · [Code](code/)

Why does a model that fits its training data work on data it has never seen, and when does it not? This chapter answers with the tools of statistical learning theory: the bias–variance trade-off, PAC learning, the VC dimension, Rademacher complexity and generalization bounds, and then the double descent that modern, very large models show and the classical bounds do not predict.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain why a model that fits its training data can still fail on new data, what underfitting and overfitting look like, and what more data or a simpler model changes |
| L2 | Formal setup, worked example, Python | Define risk and empirical risk, split test error into bias, variance and noise, find the VC dimension of simple classes, and compute a Rademacher complexity by hand and by simulation |
| L3 | Derivations, in practice, Rust | Derive the bias–variance decomposition, the finite-class bound, the Sauer–Shelah lemma and the Rademacher bound; read learning and validation curves to decide what to change |
| L4 | Theory and proofs, at scale | State the fundamental theorem of PAC learning with its upper and lower bounds, and the no-free-lunch theorem; choose the primal or the dual solve when features outnumber examples |
| L5 | Architecture and trade-offs | Use the theory to decide whether to buy data, capacity or regularization, and say which guarantees still hold once a model is deployed |
| L6 | Frontier | Explain double descent, benign overfitting, nonvacuous PAC-Bayes bounds and scaling laws, and why uniform bounds say little about large networks |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.1 Linear regression](../01-linear-regression/README.md) | Least squares, training and test error | L2 |
| [12.2 Regularization](../02-regularization/README.md) | Ridge regression, cross-validation | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Test sets, Hoeffding’s inequality, the winner’s curse | L2 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) and [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Expectation and variance, the union bound, concentration inequalities | L2 |
| [2.3 NumPy and vectorization](../../part-02-programming-and-tools/03-numpy-and-vectorization.md) | Python | L2 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | The SVD and the pseudo-inverse | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

## [L1] The big idea

A model is fitted to the examples it has, but it is used on examples it has not seen. Learning theory asks when doing well on the first predicts doing well on the second, and how many examples that takes.

**Two ways to fail.** Draw a straight line through points that lie on a curve, and the line misses on the training data and on new data alike: the model is too simple for the pattern, which is *underfitting*. Draw a wiggly curve through every training point, and it fits them exactly but swings wildly between them, so it misses new points: the model has learned the noise along with the pattern, which is *overfitting*. The best model usually sits between the two.

**Bias and variance.** Imagine fitting the same kind of model to many different training sets from the same source. *Bias* is how far the average fit is from the truth: a straight line has a large bias for a curved pattern however much data it sees. *Variance* is how much the fits differ from one training set to the next: a very flexible curve changes a lot with every new sample. Test error is bias squared, plus variance, plus noise that no model can remove. Making a model more flexible usually trades bias for variance.

**Capacity.** A class of models with more capacity can fit more patterns. One way to measure capacity is to ask how many points the class can label in every possible way. A threshold on a line (“at or above t means yes”) can label one point either way, but it cannot label two points yes-then-no, so its capacity is 1. That number, the *VC dimension*, decides how much data guarantees that training error tracks test error.

**Why more data helps.** With few examples, a flexible model can find a pattern that fits them by chance. As examples accumulate, chance patterns become rarer while the real one stays, so training error and test error come together. Learning theory turns this into numbers: with 1,661 examples, every one of 101 candidate thresholds has a training error within 0.05 of its true error, with 95% confidence.

**A memorization test.** Give a model labels that are pure noise. If it can still fit them perfectly, its training score says nothing about what it has learned. A fully grown decision tree fits shuffled labels on the digits data perfectly, and on new images it is then right 9% of the time, no better than guessing: capacity a model does not need is capacity it can use to memorize.

**What the guarantees are, and are not.** The classical results bound the gap between training and test error in the worst case over all data sources, so they are safe but often very loose. Modern networks have far more parameters than training examples, fit their training data exactly, and still predict well, which these bounds cannot explain. The top layer of this chapter is about why.

**In practice.** Hold out data and look at two numbers, training error and validation error. If both are high, the model is too simple: add features or capacity. If there is a big gap between them, the model is too flexible for the data: add data, regularize or simplify. Learning curves, the two errors plotted against the amount of training data, show which case you are in.

## [L2] Formal setup

**Data and loss.** Examples (x, y) come independently from an unknown distribution D. A hypothesis h maps x to a prediction, and a loss ℓ(h(x), y) scores it: squared error (h(x) − y)² for regression, the 0–1 loss 1\[h(x) ≠ y\] for classification. The class H is the set of hypotheses the learner may choose from: all lines, all polynomials of degree 5, all thresholds on a line.

**Risk.** The risk is the expected loss on new data, and the empirical risk is the average loss on the training set S of m examples:

```math
R(h) = \mathbb{E}_{(x,y)\sim D}\,\ell(h(x), y), \qquad \widehat R_S(h) = \frac{1}{m}\sum_{i=1}^m \ell(h(x_i), y_i)
```

Empirical risk minimization (ERM) picks ĥ = argmin over h in H of R̂\_S(h). The *generalization gap* is R(ĥ) − R̂\_S(ĥ). If R\* is the lowest risk of any function at all (the Bayes risk), the excess risk splits into two parts:

```math
R(\hat h) - R^* = \underbrace{\Big(R(\hat h) - \inf_{h\in H} R(h)\Big)}_{\text{estimation error}} + \underbrace{\Big(\inf_{h\in H} R(h) - R^*\Big)}_{\text{approximation error}}
```

A bigger class lowers the approximation error and raises the estimation error.

**The bias–variance decomposition.** For squared loss, with y = f(x) + ε, E\[ε\] = 0, Var(ε) = σ², and ĥ\_S fitted on a random training set S, the expected error at a point x is

```math
\mathbb{E}_{S,\varepsilon}\big[(y - \hat h_S(x))^2\big] = \underbrace{\big(f(x) - \mathbb{E}_S\,\hat h_S(x)\big)^2}_{\text{bias}^2} + \underbrace{\mathrm{Var}_S\big(\hat h_S(x)\big)}_{\text{variance}} + \underbrace{\sigma^2}_{\text{noise}}
```

Averaging over x gives the test error. For the 0–1 loss there is no split this clean.

**PAC learning.** A class H is *PAC learnable* (probably approximately correct; Valiant, 1984) if some algorithm and some sample size m(ε, δ) make the following hold for every distribution D: with probability at least 1 − δ over a training set of m(ε, δ) examples, the algorithm returns an h with R(h) ≤ min over h′ in H of R(h′) + ε. In the *realizable* case some h in H has zero risk; in the *agnostic* case none need.

**Shattering and the VC dimension.** H *shatters* a set of points if it produces all 2^k labelings of them. The *growth function* Π\_H(m) is the largest number of labelings H produces on any m points, at most 2^m. The *VC dimension* d (Vapnik and Chervonenkis, 1971) is the size of the largest shattered set.

| Class | VC dimension |
| --- | --- |
| Thresholds on a line, 1 when x ≥ t | 1 |
| Thresholds facing either way | 2 |
| Intervals on a line | 2 |
| Half-planes in the plane | 3 |
| Half-spaces in R^k | k + 1 |
| Axis-aligned rectangles in the plane | 4 |
| Sign of a polynomial of degree q in one variable | q + 1 |
| Sign of sin(ωx), one parameter ω | Infinite |

The last row shows that the VC dimension is not the number of parameters: one parameter can be enough to shatter any number of points.

**Rademacher complexity.** For a sample S = (x₁, …, x\_m) and independent signs σᵢ = ±1, each with probability 1/2, the empirical Rademacher complexity of a class G of real-valued functions is

```math
\widehat{\mathfrak R}_S(G) = \mathbb{E}_\sigma\Big[\sup_{g\in G}\frac{1}{m}\sum_{i=1}^m \sigma_i\, g(x_i)\Big], \qquad \mathfrak R_m(G) = \mathbb{E}_S\,\widehat{\mathfrak R}_S(G)
```

It measures how well the class can match random noise on this very sample: 1 for a class of ±1 functions that shatters S, near 0 for a class that can barely bend. Unlike the VC dimension it depends on the data, and it works for real-valued functions (Bartlett and Mendelson, 2002).

**The bounds.** With probability at least 1 − δ over the training set, for every h in H at once (Mohri, Rostamizadeh and Talwalkar, 2018):

| Setting | R(h) − R̂\_S(h) is at most |
| --- | --- |
| Finite H, agnostic | √((ln \|H\| + ln(2/δ))/(2m)) |
| VC dimension d, 0–1 loss | √(2d ln(em/d)/m) + √(ln(1/δ)/(2m)) |
| Loss in \[0, 1\], Rademacher complexity of the loss class G | 2ℜ\_m(G) + √(ln(1/δ)/(2m)) |
| The same, from the sample at hand | 2ℜ̂\_S(G) + 3√(ln(2/δ)/(2m)) |

In the realizable case with finite H, m ≥ (ln |H| + ln(1/δ))/ε examples make every h that fits the training data exactly have risk at most ε. For the 0–1 loss with labels ±1, the Rademacher complexity of the loss class is half that of H.

**Library naming.**

| Quantity | Where | Watch for |
| --- | --- | --- |
| Learning curve | `sklearn.model_selection.learning_curve` | `train_sizes` given as floats are fractions of each training fold, not of all the data |
| Validation curve | `validation_curve` | `param_name` carries the pipeline step’s prefix, such as `logisticregression__alpha` |
| Penalty strength | `LogisticRegression(alpha=...)` | `C` is deprecated in scikit-learn 1.10; `alpha` = 1/`C` |
| Minimum-norm least squares | `numpy.linalg.lstsq` | With more columns than rows it returns the minimum-norm solution; `rcond=None` treats singular values below machine epsilon × max(n, p) × the largest as zero |

## [L2] Worked example

Four small calculations, each done by hand and checked by `worked_example.py`: the bias–variance trade-off for a shrunk average, shattering on a line, sample sizes for a finite class, and the Rademacher complexity of thresholds on three points.

**Step 1: bias and variance of a shrunk mean.** Four measurements come from a distribution with mean μ = 1 and variance σ² = 4, so their average x̄ has variance σ²/4 = 1. Instead of x̄, estimate μ by c·x̄ for some c between 0 and 1. Its bias is (c − 1)μ and its variance c² · 1, so its mean squared error is (c − 1)² + c².

| c | Bias² | Variance | MSE | Simulated MSE |
| --- | --- | --- | --- | --- |
| 0 | 1.0000 | 0 | 1.0000 | 1.0000 |
| 0.25 | 0.5625 | 0.0625 | 0.6250 | 0.6243 |
| 0.5 | [0.2500](../../part-00-orientation/05-the-ml-recipe.md) | 0.2500 | 0.5000 | 0.4992 |
| 0.75 | 0.0625 | 0.5625 | 0.6250 | 0.6248 |
| 1 | 0 | 1.0000 | 1.0000 | 1.0011 |

The derivative 2(c − 1) + 2c is zero at c = 1/2: the best estimator here is biased, and it halves the error of the unbiased average by cutting its variance to a quarter. In general the best c is μ²/(μ² + σ²/n), which depends on the unknown μ; that is why the amount of shrinkage is tuned on data, like the penalty of ridge regression (chapter [12.2](../02-regularization/README.md)). The simulation averages 200,000 sets of four draws.

**Step 2: shattering on a line.** Thresholds h\_t(x) = 1 when x ≥ t. One point can be labelled 0 (t above it) or 1 (t below it), so it is shattered. Two points x₁ < x₂ get 00, 01 and 11, but never 10, because a threshold that includes x₁ also includes x₂. The VC dimension of thresholds is 1. Intervals \[a, b\] label two points every way (00 with an empty interval, then 10, 01 and 11), but three points x₁ < x₂ < x₃ never get 101, because an interval containing x₁ and x₃ contains x₂. Their VC dimension is 2. The script finds 3 of 4 labelings for thresholds on two points and 7 of 8 for intervals on three, missing exactly (1, 0) and (1, 0, 1).

**Step 3: how many examples.** Take the finite class of 101 thresholds t = 0, 0.01, …, 1, and ask for ε = 0.05 with δ = 0.05.

- Realizable, when some threshold makes no mistakes: m ≥ (ln 101 + ln 20)/0.05 = (4.615 + 2.996)/0.05 = 152.2, so 153 examples.
- Agnostic: m ≥ (ln 101 + ln 40)/(2 · 0.05²) = (4.615 + 3.689)/0.005 = 1,660.8, so 1,661 examples. Not assuming that a perfect threshold exists costs a factor of about 11, from 1/ε to 1/(2ε²).

For all thresholds, an infinite class with d = 1, the VC bound at m = 1,661 is √(2 ln(1661e)/1661) + √(ln 20/3322) = 0.1007 + 0.0300 = 0.1307. It is looser than the 0.05 of the 101-point grid: the VC bound pays a factor ln m and larger constants for covering every threshold at once.

**Step 4: a Rademacher complexity by hand.** On three points x₁ < x₂ < x₃, one-sided thresholds with values ±1 produce four labelings: (−,−,−), (−,−,+), (−,+,+) and (+,+,+). For each of the eight equally likely sign vectors σ, take the labeling that agrees with σ best and record (1/3) Σ σᵢhᵢ:

| σ | Best labeling | (1/3) Σ σᵢhᵢ |
| --- | --- | --- |
| (−,−,−) | (−,−,−) | 1 |
| (−,−,+) | (−,−,+) | 1 |
| (−,+,−) | (−,−,−) | 1/3 |
| (−,+,+) | (−,+,+) | 1 |
| (+,−,−) | (−,−,−) | 1/3 |
| (+,−,+) | (−,−,+) | 1/3 |
| (+,+,−) | (+,+,+) | 1/3 |
| (+,+,+) | (+,+,+) | 1 |

The four sign vectors that a threshold can copy exactly score 1, and the other four score 1/3, so R̂ = (4 · 1 + 4 · 1/3)/8 = 2/3. A class that shattered the three points would copy all eight and score 1. Massart’s lemma bounds a class of N labelings of m points by √(2 ln N/m) = √(2 ln 4/3) = 0.9614: valid, but far from 2/3.

## [L2] Python

The bias–variance trade-off and the capacity of three classes, measured. Polynomials of degree 3 give the lowest test error on the simulated curve; above degree 6 the variance explodes. The number of ways lines can label points in the plane follows Cover’s formula exactly, and so does the share of random labels a linear model can fit.

| Script | What it does | Layer |
| --- | --- | --- |
| `worked_example.py` | The four calculations of the worked example | L2 |
| `bias_variance.py` | Bias, variance and test error of polynomial fits of degree 0 to 10 (writes `bias_variance.csv`) | L2 |
| `capacity.py` | Growth functions, Rademacher complexities and random labels (writes `separable.csv`) | L2 |
| `practice_pipeline.py` | Learning curves, a validation curve and a random-label test on the digits (writes `learning_curves.csv`) | L3 |
| `double_descent.py` | Test error of minimum-norm least squares on 5 to 10,000 random features (writes `double_descent.csv`) | L4 |
| `timings.py` | Primal, dual and SVD ridge solves, and a Rademacher estimate on 100,000 points | L4 |
| `exercises_check.py` | The numbers in the exercise answer sketches | All |

**The data.** Simulations with fixed seeds, so every number can be reproduced, and the 1,797 handwritten digits that ship with scikit-learn (chapter [12.4](../04-evaluation-and-metrics/README.md)).

### Bias and variance, measured: `bias_variance.py`

The truth is a sine curve. Each of 2,000 training sets has 25 points at random positions, and a polynomial of each degree is fitted to each set. At every test point the script averages the 2,000 fits: the squared gap between that average and the truth is the bias², and the spread of the fits around it is the variance. Fresh noisy test labels give the test error directly, so the decomposition can be checked. Legendre polynomials span the same functions as 1, x, x², … with far better numerical conditioning.

```python
"""Bias and variance of polynomial regression, measured by simulation.

The truth is f(x) = sin(2 pi x) on [0, 1], with noise of standard deviation 0.3. Each of
2,000 training sets has 25 points drawn uniformly; a polynomial of each degree from 0 to 10
is fitted to every set by least squares. At 200 test points, bias^2 is the squared gap
between the average fit and f, and the variance is the spread of the fits around their
average. The median over training sets shows how much of the average comes from a few sets
whose points leave a gap near an edge. Writes bias_variance.csv for the chart.
"""

import numpy as np
from numpy.polynomial import legendre

rng = np.random.default_rng(1)
SIGMA, N, REPS = 0.3, 25, 2000
DEGREES = range(11)
x_test = np.linspace(0, 1, 200)
f_test = np.sin(2 * np.pi * x_test)


def design(x: np.ndarray, degree: int) -> np.ndarray:
    """Legendre polynomials of 2x - 1: the same fits as powers of x, better conditioned."""
    return legendre.legvander(2 * x - 1, degree)


x_train = rng.uniform(0, 1, size=(REPS, N))
y_train = np.sin(2 * np.pi * x_train) + rng.normal(0, SIGMA, size=(REPS, N))
y_fresh = f_test + rng.normal(0, SIGMA, size=(REPS, x_test.size))

rows = []
print(f"{REPS} training sets of {N} points; noise variance {SIGMA**2:.2f}")
print("degree   bias^2  variance  sum+noise  test MSE  median  train MSE")
for degree in DEGREES:
    fits = np.empty((REPS, x_test.size))
    train_mse = np.empty(REPS)
    test_design = design(x_test, degree)
    for r in range(REPS):
        a = design(x_train[r], degree)
        w = np.linalg.lstsq(a, y_train[r], rcond=None)[0]
        fits[r] = test_design @ w
        train_mse[r] = np.mean((a @ w - y_train[r]) ** 2)
    mean_fit = fits.mean(axis=0)
    bias2 = float(np.mean((mean_fit - f_test) ** 2))
    variance = float(np.mean(fits.var(axis=0)))
    per_set = np.mean((fits - y_fresh) ** 2, axis=1)
    test_mse = float(per_set.mean())
    rows.append((degree, bias2, variance, test_mse, float(train_mse.mean())))
    print(
        f"{degree:6d} {bias2:8.4f} {variance:9.4f} {bias2 + variance + SIGMA**2:10.4f}"
        f" {test_mse:9.4f} {np.median(per_set):7.4f} {train_mse.mean():10.4f}"
    )

best = min(rows, key=lambda r: r[3])
print(
    f"lowest test MSE: degree {best[0]} ({best[3]:.4f}); the noise floor is {SIGMA**2:.4f}"
)

with open("bias_variance.csv", "w") as out:
    out.write("degree,bias2,variance,noise,test_mse,train_mse\n")
    for degree, bias2, variance, test_mse, train_mse_mean in rows:
        out.write(
            f"{degree},{bias2:.5f},{variance:.5f},{SIGMA**2:.5f},{test_mse:.5f},"
            f"{train_mse_mean:.5f}\n"
        )
```

Output:

```text
2000 training sets of 25 points; noise variance 0.09
degree   bias^2  variance  sum+noise  test MSE  median  train MSE
     0   0.4975    0.0239     0.6114    0.6110  0.6048     0.5691
     1   0.2002    0.0274     0.3176    0.3173  0.3115     0.2622
     2   0.2029    0.0703     0.3633    0.3625  0.3322     0.2425
     3   0.0048    0.0223     0.1172    0.1171  0.1115     0.0787
     4   0.0060    0.0492     0.1452    0.1454  0.1186     0.0745
     5   0.0000    0.1249     0.2150    0.2150  0.1219     0.0683
     6   0.0005    0.4071     0.4975    0.4972  0.1344     0.0648
     7   0.0030   15.3184    15.4114   15.4116  0.1566     0.0614
     8   0.0212   49.3196    49.4308   49.4358  0.2002     0.0578
     9   0.7983  476.1287   477.0169  477.0430  0.3145     0.0542
    10   2.2926 9291.7255  9294.1081 9294.2204  0.6921     0.0505
lowest test MSE: degree 3 (0.1171); the noise floor is 0.0900
```

**Reading it.**

- Training error falls at every degree, from 0.569 to 0.051, below the noise variance of 0.09: the flexible fits are tracking noise. Test error falls from 0.611 to 0.117 at degree 3 and then rises. Training error alone always picks the most flexible model.
- The decomposition holds: bias² + variance + 0.09 matches the measured test error to within 0.001 up to degree 7 and within 0.01% above it, for example 0.1172 against 0.1171 at degree 3.
- By degree 3 the bias is almost gone (0.0048), and by degree 5 it is 0.0000 to four decimals; beyond that the test error is nearly all variance. The bias² that reappears at degrees 9 and 10 is an artefact: a handful of wild fits drag the average fit away from the truth.
- At degree 10 the mean test error is 9,294 but the median over training sets is 0.69. A few training sets leave a gap near 0 or 1, and the polynomial shoots off there. Variance is about the worst training sets as much as the typical one.

![Test error is lowest at degree 3, where bias has fallen and variance is still small. bias_variance.csv from bias_variance.py · polynomial degrees 0 to 10 · 2,000 training sets of 25 points each](images/1-test-error-is-lowest-at-degree.png)

*bias\_variance.csv from bias\_variance.py · polynomial degrees 0 to 10 · 2,000 training sets of 25 points each*

### Capacity, three ways: `capacity.py`

The first part counts the labelings that lines can produce on n random points by testing each of the 2^n labelings with a linear program: a labeling is separable when some w and b give yᵢ(w·xᵢ + b) ≥ 1 for every point. The second estimates Rademacher complexities with 2,000 random sign vectors each; for thresholds and intervals the supremum over the class is exact, from prefix sums of the signs (the derivations layer shows why). The third gives a linear classifier random labels.

```python
"""Measuring the capacity of a class of models three ways.

Part 1: growth functions by brute force. Each labeling of n random points in the plane is
tested for separability by a line with a linear program, and the count is compared with
Cover's formula, Sauer's bound and 2^n; axis-aligned rectangles shatter 4 points but not 5.
Part 2: empirical Rademacher complexity by Monte Carlo, for thresholds and intervals on a
line (exact sup over the class by prefix sums) and for linear functions of norm at most 1.
Part 3: random labels. The share of random labelings of 40 points that a linear classifier
can fit, against Cover's formula. Writes separable.csv for the chart.
"""

import itertools
import math

import numpy as np
from scipy.optimize import linprog

rng = np.random.default_rng(2)


def separable(x: np.ndarray, y: np.ndarray) -> bool:
    """True if some w, b give y_i (w . x_i + b) >= 1 for all i: a feasibility LP."""
    n, d = x.shape
    a_ub = -y[:, None] * np.hstack([x, np.ones((n, 1))])
    res = linprog(np.zeros(d + 1), A_ub=a_ub, b_ub=-np.ones(n), bounds=(None, None))
    return bool(res.status == 0)


def cover_count(n: int, dims: int) -> int:
    """Labelings of n points in general position separable by an affine hyperplane in R^dims."""
    return 2 * sum(math.comb(n - 1, k) for k in range(dims + 1))


print("Part 1: growth function of lines in the plane (VC dimension 3)")
print("  n   separable  Cover  Sauer   2^n")
for n in range(1, 9):
    x = rng.normal(size=(n, 2))
    count = sum(
        separable(x, np.array(labels))
        for labels in itertools.product((-1.0, 1.0), repeat=n)
    )
    sauer = sum(math.comb(n, i) for i in range(4))
    print(f"  {n}  {count:9d}  {cover_count(n, 2):5d}  {sauer:5d}  {2**n:4d}")

xor = np.array([[0.0, 0.0], [1.0, 1.0], [0.0, 1.0], [1.0, 0.0]])
xor_count = sum(
    separable(xor, np.array(labels))
    for labels in itertools.product((-1.0, 1.0), repeat=4)
)
print(
    f"  four points at the corners of a square: {xor_count} of 16 (the two XOR labelings fail)"
)


def rectangle_count(points: np.ndarray) -> int:
    """Labelings realizable by an axis-aligned rectangle: the box around the positives
    must contain no negative (the all-negative labeling uses an empty rectangle)."""
    count = 0
    for labels in itertools.product((0, 1), repeat=len(points)):
        mask = np.array(labels, dtype=bool)
        if not mask.any():
            count += 1
            continue
        lo, hi = points[mask].min(axis=0), points[mask].max(axis=0)
        inside = np.all((points >= lo) & (points <= hi), axis=1)
        count += int(not np.any(inside & ~mask))
    return count


diamond = np.array([[0.0, 1.0], [1.0, 0.0], [0.0, -1.0], [-1.0, 0.0]])
print(f"  rectangles, 4 points in a diamond: {rectangle_count(diamond)} of 16")
print(
    f"  rectangles, the diamond and its centre: "
    f"{rectangle_count(np.vstack([diamond, [0.0, 0.0]]))} of 32"
)

print("\nPart 2: empirical Rademacher complexity, 2,000 sign vectors per estimate")
print(
    "      n  thresholds  bound   intervals  bound   linear  bound  sqrt(n)*intervals"
)
DRAWS = 2000
for n in (10, 100, 1000, 10_000):
    # Thresholds and intervals depend only on the order of the points, so the points
    # need not be drawn; linear functions use n random points on the unit sphere in R^10.
    x = rng.normal(size=(n, 10))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    thr = np.empty(DRAWS)
    itv = np.empty(DRAWS)
    lin = np.empty(DRAWS)
    for k in range(DRAWS):
        s = rng.choice([-1.0, 1.0], size=n)
        prefix = np.concatenate([[0.0], np.cumsum(s)])
        total = prefix[-1]
        # threshold cut after k points, +1 above: sum = total - 2 prefix_k; both orientations
        thr[k] = np.max(np.abs(total - 2 * prefix)) / n
        # interval (i, j]: sum = 2 (prefix_j - prefix_i) - total, the empty interval included
        best_inside = np.max(prefix - np.minimum.accumulate(prefix))
        itv[k] = (2 * best_inside - total) / n
        lin[k] = np.linalg.norm(s @ x) / n
    thr_bound = math.sqrt(2 * math.log(2 * n) / n)
    itv_bound = math.sqrt(2 * math.log(n * (n + 1) / 2 + 1) / n)
    print(
        f"  {n:5d}  {thr.mean():10.4f} {thr_bound:6.4f}  {itv.mean():10.4f} {itv_bound:6.4f}"
        f"  {lin.mean():6.4f} {1 / math.sqrt(n):6.4f}  {math.sqrt(n) * itv.mean():17.3f}"
    )

print("\nPart 3: random labels on n = 40 Gaussian points; 200 labelings per dimension")
print("  dims  fitted   Cover")
N_POINTS, TRIALS = 40, 200
rows = []
for dims in (2, 6, 10, 14, 16, 18, 19, 20, 22, 24, 28, 34):
    fitted = 0
    for _ in range(TRIALS):
        x = rng.normal(size=(N_POINTS, dims))
        y = rng.choice([-1.0, 1.0], size=N_POINTS)
        fitted += separable(x, y)
    share = fitted / TRIALS
    formula = cover_count(N_POINTS, dims) / 2**N_POINTS
    rows.append((dims, share, formula))
    print(f"  {dims:4d}  {share:6.3f}  {formula:6.3f}")
print(
    f"  half of all labelings fit at dims + 1 = n/2, that is dims = {N_POINTS // 2 - 1}"
)

with open("separable.csv", "w") as out:
    out.write("dims,fitted,cover\n")
    out.writelines(
        f"{dims},{share:.3f},{formula:.4f}\n" for dims, share, formula in rows
    )
```

Output:

```text
Part 1: growth function of lines in the plane (VC dimension 3)
  n   separable  Cover  Sauer   2^n
  1          2      2      2     2
  2          4      4      4     4
  3          8      8      8     8
  4         14     14     15    16
  5         22     22     26    32
  6         32     32     42    64
  7         44     44     64   128
  8         58     58     93   256
  four points at the corners of a square: 14 of 16 (the two XOR labelings fail)
  rectangles, 4 points in a diamond: 16 of 16
  rectangles, the diamond and its centre: 21 of 32

Part 2: empirical Rademacher complexity, 2,000 sign vectors per estimate
      n  thresholds  bound   intervals  bound   linear  bound  sqrt(n)*intervals
     10      0.5347 0.7740      0.6206 0.8973  0.3086 0.3162              1.963
    100      0.1887 0.3255      0.2321 0.4130  0.0972 0.1000              2.321
   1000      0.0615 0.1233      0.0778 0.1620  0.0310 0.0316              2.459
  10000      0.0194 0.0445      0.0247 0.0595  0.0097 0.0100              2.469

Part 3: random labels on n = 40 Gaussian points; 200 labelings per dimension
  dims  fitted   Cover
     2   0.000   0.000
     6   0.000   0.000
    10   0.000   0.002
    14   0.050   0.054
    16   0.170   0.168
    18   0.380   0.375
    19   0.475   0.500
    20   0.605   0.625
    22   0.865   0.832
    24   0.945   0.946
    28   1.000   0.998
    34   1.000   1.000
  half of all labelings fit at dims + 1 = n/2, that is dims = 19
```

**Reading it.**

- Lines in the plane produce exactly Cover’s count, n² − n + 2 labelings of n points in general position: 14 of 16 at n = 4 and 58 of 256 at n = 8. Sauer’s bound for VC dimension 3 is valid but loose (93 at n = 8), and 2^n is what a class of infinite VC dimension would reach. On the corners of a square the two XOR labelings fail; no four points in general position are shattered, which is why the VC dimension is 3.
- Axis-aligned rectangles produce all 16 labelings of four points in a diamond but only 21 of the 32 labelings of the diamond and its centre: any labeling that marks the four outer points positive must mark the centre positive too.
- Every Rademacher complexity shrinks like 1/√n: √n times the interval estimate settles near 2.46. The bounds from Massart’s lemma and the growth function are 1.4 to 2.4 times the estimates for thresholds and intervals; for linear functions of norm at most 1 on unit vectors, the bound 1/√n is nearly exact, 0.0097 against 0.0100 at n = 10,000.
- Random labels: the share of labelings a linear classifier fits follows Cover’s formula within the sampling error of 200 trials, from 0.050 at 14 dimensions to 0.475 at 19 (the formula says exactly one half) and 1.000 at 28. With 40 points, a linear model goes from fitting almost no random labeling to fitting almost all of them over about ten dimensions around 20 parameters, half the number of points.

![A linear model fits half of all random labelings of 40 points once it has 20 coefficients. separable.csv from capacity.py · 40 Gaussian points · 200 random labelings per dimension](images/2-a-linear-model-fits-half-of.png)

*separable.csv from capacity.py · 40 Gaussian points · 200 random labelings per dimension*

## [L3] Derivations

Six derivations: the bias–variance decomposition, the two finite-class bounds, the Sauer–Shelah lemma, the step from the growth function to the VC bound, the Rademacher bound itself, and the one-pass algorithms behind the Monte Carlo estimates.

### 1. Bias, variance and noise

Fix a point x and write ĥ = ĥ\_S(x) for the fit from training set S and h̄ = E\_S ĥ for its average over training sets. Split the error into three pieces:

```math
y - \hat h = \underbrace{(y - f(x))}_{\varepsilon} + \underbrace{(f(x) - \bar h)}_{\text{constant}} + \underbrace{(\bar h - \hat h)}_{\text{mean } 0 \text{ over } S}
```

Square and take the expectation over the noise and over S. The noise ε has mean 0 and is independent of the training set, so it is uncorrelated with the other two pieces; the last piece has mean 0 and multiplies a constant. All three cross terms vanish, leaving σ² + (f(x) − h̄)² + E\_S(h̄ − ĥ)²: noise, bias² and variance. Training error has no such decomposition, because the training labels were used to fit ĥ. For least squares with p coefficients on fixed inputs, the expected training error falls short of the expected error on fresh labels at the same inputs by exactly 2σ²p/n, the optimism that Mallows’ C\_p and the AIC add back.

### 2. Finite classes: Hoeffding plus a union bound

*Agnostic.* For one fixed h with loss in \[0, 1\], R̂\_S(h) is an average of m independent terms with mean R(h), so Hoeffding’s inequality (chapter [12.4](../04-evaluation-and-metrics/README.md)) gives P(|R̂\_S(h) − R(h)| > ε) ≤ 2e^(−2mε²). The learner chooses h after seeing the data, so the bound must hold for all h at once; the union bound adds the probabilities:

```math
P\big(\exists h\in H:\ |\widehat R_S(h) - R(h)| \gt \varepsilon\big) \le 2|H|\,e^{-2m\varepsilon^2} = \delta \iff \varepsilon = \sqrt{\frac{\ln|H| + \ln(2/\delta)}{2m}}
```

*Realizable.* A fixed h with R(h) > ε makes no mistake on one example with probability below 1 − ε, and on m independent examples below (1 − ε)^m ≤ e^(−εm). At most |H| such h exist, so the chance that any of them fits the training data perfectly is at most |H|e^(−εm), which is at most δ once m ≥ (ln |H| + ln(1/δ))/ε. The realizable rate 1/ε beats the agnostic 1/ε² because a bad hypothesis is caught by a single mistake instead of by an average.

### 3. The Sauer–Shelah lemma

Let Φ\_d(m) = Σ\_{i ≤ d} C(m, i). The claim is that a class of VC dimension d produces at most Φ\_d(m) labelings of any m points (Sauer, 1972; Shelah, 1972; Vapnik and Chervonenkis, 1971). Induct on m + d. Take points x₁, …, x\_m and the set A of labelings H produces on them. Drop x\_m. Let A₁ be the labelings of the first m − 1 points, and A₂ those of them that appear in A with x\_m labelled both 0 and 1. Every labeling in A is counted once in A₁, plus once more in A₂ if it has a twin that differs only at x\_m, so |A| = |A₁| + |A₂|. A₁ shatters nothing larger than H does, so |A₁| ≤ Φ\_d(m − 1). If A₂ shattered a set T, A would shatter T together with x\_m, so A₂ has VC dimension at most d − 1 and |A₂| ≤ Φ\_{d−1}(m − 1). Pascal’s rule C(m − 1, i) + C(m − 1, i − 1) = C(m, i) adds the two to Φ\_d(m).

For m ≥ d the sum is at most (em/d)^d, because (d/m)^d Φ\_d(m) ≤ Σ\_i C(m, i)(d/m)^i = (1 + d/m)^m ≤ e^d. A finite VC dimension turns 2^m into a polynomial m^d: the dichotomy that makes infinite classes learnable.

### 4. From the growth function to the VC bound

*Massart’s lemma.* For a finite set A of vectors in R^m with length at most r, and any t > 0, Jensen’s inequality and the union of exponentials give

```math
e^{\,t\,\mathbb{E}\sup_{a\in A}\sum_i \sigma_i a_i} \le \mathbb{E}\,e^{\,t\sup_a \sum_i\sigma_i a_i} \le \sum_{a\in A}\prod_i \mathbb{E}\,e^{t\sigma_i a_i} \le |A|\,e^{t^2 r^2/2}
```

using E e^(tσa) = cosh(ta) ≤ e^(t²a²/2). Taking logs, E sup ≤ ln|A|/t + tr²/2, smallest at t = √(2 ln|A|)/r, where it equals r√(2 ln |A|).

*The VC bound.* The labelings of a class with values ±1 are vectors of length √m, and there are at most Π\_H(m) of them, so R̂\_S(H) ≤ √(2 ln Π\_H(m)/m) ≤ √(2d ln(em/d)/m) by Sauer–Shelah. For the 0–1 loss the loss class has half the Rademacher complexity of H, and the Rademacher bound doubles it again, so the two factors cancel: R(h) ≤ R̂\_S(h) + √(2d ln(em/d)/m) + √(ln(1/δ)/(2m)), the VC row of the formal setup’s table.

### 5. The Rademacher bound

Let G be a class of functions with values in \[0, 1\] (the losses of the hypotheses), and let Φ(S) = sup\_g (E g − Ê\_S g), the worst gap between true and empirical mean.

*Concentration.* Changing one of the m examples changes Ê\_S g by at most 1/m for every g, so it changes Φ by at most 1/m. McDiarmid’s inequality then gives Φ(S) ≤ E Φ + √(ln(1/δ)/(2m)) with probability at least 1 − δ.

*Symmetrization.* Bring in a ghost sample S′ of m fresh examples, so that E g = E\_{S′} Ê\_{S′} g, and move the supremum inside the expectation:

```math
\mathbb{E}\,\Phi \le \mathbb{E}_{S,S'}\sup_g \frac{1}{m}\sum_{i=1}^m \big(g(z'_i) - g(z_i)\big) = \mathbb{E}_{S,S',\sigma}\sup_g \frac{1}{m}\sum_{i=1}^m \sigma_i\big(g(z'_i) - g(z_i)\big) \le 2\,\mathfrak R_m(G)
```

The equality holds because swapping zᵢ and z′ᵢ does not change the distribution, so random signs can be put in front of each difference; the last step splits the supremum into two. Together: R(h) ≤ R̂\_S(h) + 2ℜ\_m(G) + √(ln(1/δ)/(2m)) for all h at once. Replacing ℜ\_m by its sample estimate ℜ̂\_S costs one more application of McDiarmid and the constant 3 in the formal setup’s table.

### 6. Exact suprema in one pass

Sort the points and let P\_k = σ₁ + … + σ\_k be the prefix sums of the signs, with P₀ = 0 and total S = P\_m.

*Thresholds.* A cut after k points with +1 above gives Σ σᵢhᵢ = (S − P\_k) − P\_k = S − 2P\_k, so the best cut is S − 2 min\_k P\_k, and the reverse orientation gives 2 max\_k P\_k − S.

*Intervals.* With +1 on the points k + 1, …, j and −1 elsewhere, Σ σᵢhᵢ = 2(P\_j − P\_k) − S. The best interval maximizes P\_j − P\_k over k ≤ j: the maximum subarray sum, at least 0 thanks to the empty interval. Kadane’s algorithm finds it in one pass by keeping the best sum of a run ending at the current point, max(0, run + σᵢ); equivalently, it is the largest gap between a prefix sum and the smallest prefix sum before it, which `capacity.py` computes with `np.minimum.accumulate`.

Each supremum costs O(m) per sign vector instead of O(m²) intervals times O(m) to sum each one, which is what makes estimates on 100,000 points cheap (the Rust layer).

## [L3] In practice

The bounds are rarely tight enough to set a sample size, but their shape tells you which way to move: the gap between training and test error shrinks as data grows and widens as capacity grows. Learning curves tell you where you are.

### A workflow

1. Fix the validation scheme and a baseline first: cross-validation for choices (chapter [12.2](../02-regularization/README.md)), a test set used once at the end (chapter [12.4](../04-evaluation-and-metrics/README.md)).
2. Fit a model of moderate capacity and measure its training and validation error.
3. Plot learning curves: both errors against the number of training examples.
4. Read them. Both errors high and close together means high bias: add features or capacity, or weaken the regularization; more data will not help. A large gap that narrows as data grows means high variance: more data will help, and so will regularizing, simplifying or averaging many models (chapter [12.9](../09-ensembles/README.md)). Training error near zero at every size means the model can memorize: check what it does with shuffled labels.
5. Sweep the main capacity setting with a validation curve, and take the best value or the simplest one within a standard error of it.
6. Confirm the final model once on the test set.

### The capacity setting of each model

| Model | Capacity grows with | Chapter |
| --- | --- | --- |
| Linear and logistic regression | More features, a smaller penalty | 12.1–12.3 |
| Polynomials and splines | Higher degree, more knots | 12.1 |
| k-nearest neighbours | A smaller k | 12.6 |
| Support vector machines | A larger C, a narrower kernel | 12.7 |
| Decision trees | More depth, fewer examples per leaf | 12.8 |
| Gradient boosting | More rounds, deeper trees | 12.9 |
| Neural networks | Width, depth, training time; less weight decay or dropout | Part XIII |

### Learning curves on the digits: `practice_pipeline.py`

Three models on the 1,797 digit images, with 5-fold cross-validation: logistic regression with a heavy penalty (α = 1,000), the same with α = 1, and a decision tree grown until every leaf is pure. `learning_curve` trains each on 10% to 100% of each training fold; `validation_curve` sweeps α; the last part shuffles the labels.

```python
"""Diagnosing underfitting and overfitting on the digits data (1,797 images, 10 classes).

1. Learning curves: training and cross-validated accuracy against the number of training
   images, for a too-simple model, a balanced one and a too-flexible one.
2. A validation curve: accuracy against the penalty strength alpha of logistic regression.
3. A random-label test: how much of a shuffled labeling each model can memorize.
Writes learning_curves.csv for the chart.
"""

import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    StratifiedKFold,
    cross_validate,
    learning_curve,
    validation_curve,
)
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

x, y = load_digits(return_X_y=True)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)


def logistic(alpha: float) -> Pipeline:
    return make_pipeline(
        StandardScaler(), LogisticRegression(alpha=alpha, max_iter=5000)
    )


models = {
    "too simple (logistic, alpha 1000)": logistic(1000.0),
    "balanced (logistic, alpha 1)": logistic(1.0),
    "too flexible (full tree)": make_pipeline(DecisionTreeClassifier(random_state=0)),
}
slugs = dict(zip(models, ("simple", "balanced", "flexible"), strict=True))

print(f"1. Learning curves, {len(y)} images, 5-fold cross-validation")
rows = []
for name, model in models.items():
    sizes, train, test = learning_curve(
        model, x, y, train_sizes=np.linspace(0.1, 1.0, 8), cv=cv, scoring="accuracy"
    )
    print(f"  {name}")
    print("     n   train      cv     gap")
    for n, tr, te in zip(sizes, train.mean(axis=1), test.mean(axis=1), strict=True):
        rows.append((slugs[name], int(n), float(tr), float(te)))
        print(f"  {n:4d}  {tr:6.4f}  {te:6.4f}  {tr - te:6.4f}")

print("\n2. Validation curve for logistic regression: accuracy against alpha")
alphas = np.logspace(-3, 4, 8)
train, test = validation_curve(
    logistic(1.0),
    x,
    y,
    param_name="logisticregression__alpha",
    param_range=alphas,
    cv=cv,
)
print("     alpha   train      cv")
for a, tr, te in zip(alphas, train.mean(axis=1), test.mean(axis=1), strict=True):
    print(f"  {a:8.3g}  {tr:6.4f}  {te:6.4f}")

print("\n3. Random labels: training accuracy on a shuffled labeling (chance is 0.10)")
shuffled = np.random.default_rng(3).permutation(y)
for name, model in (
    ("full tree", make_pipeline(DecisionTreeClassifier(random_state=0))),
    ("logistic, alpha 0.001", logistic(0.001)),
    ("logistic, alpha 1", logistic(1.0)),
):
    res = cross_validate(model, x, shuffled, cv=cv, return_train_score=True)
    print(
        f"  {name:22s} train {res['train_score'].mean():.4f}"
        f"  cross-validated {res['test_score'].mean():.4f}"
    )

with open("learning_curves.csv", "w") as out:
    out.write("model,n_train,train_accuracy,cv_accuracy\n")
    out.writelines(f"{m},{n},{tr:.4f},{te:.4f}\n" for m, n, tr, te in rows)
```

Output:

```text
1. Learning curves, 1797 images, 5-fold cross-validation
  too simple (logistic, alpha 1000)
     n   train      cv     gap
   143  0.7357  0.5153  0.2203
   328  0.8720  0.7641  0.1079
   513  0.8955  0.8414  0.0541
   697  0.8956  0.8587  0.0369
   882  0.9147  0.8798  0.0349
  1067  0.9233  0.8926  0.0307
  1252  0.9228  0.9021  0.0208
  1437  0.9182  0.9037  0.0144
  balanced (logistic, alpha 1)
     n   train      cv     gap
   143  1.0000  0.8030  0.1970
   328  1.0000  0.9088  0.0912
   513  1.0000  0.9366  0.0634
   697  1.0000  0.9449  0.0551
   882  1.0000  0.9505  0.0495
  1067  1.0000  0.9527  0.0473
  1252  0.9994  0.9616  0.0378
  1437  0.9987  0.9694  0.0293
  too flexible (full tree)
     n   train      cv     gap
   143  1.0000  0.5788  0.4212
   328  1.0000  0.6834  0.3166
   513  1.0000  0.7529  0.2471
   697  1.0000  0.7913  0.2087
   882  1.0000  0.7902  0.2098
  1067  1.0000  0.8191  0.1809
  1252  1.0000  0.8458  0.1542
  1437  1.0000  0.8592  0.1408

2. Validation curve for logistic regression: accuracy against alpha
     alpha   train      cv
     0.001  1.0000  0.9572
      0.01  1.0000  0.9605
       0.1  1.0000  0.9638
         1  0.9987  0.9694
        10  0.9875  0.9666
       100  0.9595  0.9471
     1e+03  0.9182  0.9037
     1e+04  0.8506  0.8375

3. Random labels: training accuracy on a shuffled labeling (chance is 0.10)
  full tree              train 1.0000  cross-validated 0.0890
  logistic, alpha 0.001  train 0.2419  cross-validated 0.1074
  logistic, alpha 1      train 0.2407  cross-validated 0.1074
```

**Reading it.**

- Too simple: with all 1,437 training images, training accuracy is 0.918 and cross-validated accuracy 0.904. The gap has closed to 0.014, but both are low, and the last three sizes add almost nothing: high bias, which more data will not fix. At 143 images even this model has a gap of 0.220: every model has variance when data is scarce.
- Balanced: training accuracy stays at 0.999 to 1.000 while cross-validated accuracy climbs from 0.803 to 0.969. The gap, 0.029 at the end, is still closing, so more images would still help a little.
- Too flexible: the tree is perfect on its training data at every size, and its cross-validated accuracy rises from 0.579 to 0.859, a gap of 0.141 at the end. High variance: more data helps (0.28 so far), and averaging many trees is the usual fix (chapter [12.9](../09-ensembles/README.md)).
- The validation curve peaks at α = 1 with 0.969. With weaker penalties the training accuracy reaches 1.000 and validation slips to 0.957 at α = 0.001; with stronger ones both fall together, to 0.851 and 0.838 at α = 10,000, the signature of bias.
- On shuffled labels the tree again scores 1.000 on its training data and 0.089 on held-out folds, chance level: its perfect training score never meant anything. Logistic regression, with 650 coefficients for 1,437 training images, fits only 24% of a shuffled labeling even with almost no penalty, so its 0.999 on the real labels reflects structure it found, not noise it memorized.

![The tree never closes its gap; the heavily penalized model closes it at a low level. learning_curves.csv from practice_pipeline.py · 1,797 digit images · training sizes 143 to 1,437 · 5 folds](images/3-the-tree-never-closes-its-gap.png)

*learning\_curves.csv from practice\_pipeline.py · 1,797 digit images · training sizes 143 to 1,437 · 5 folds*

### Common mistakes

- Reading a small gap between training and validation error as proof of a good model: both can be bad, which is high bias.
- Adding data to a high-bias model, or capacity to a high-variance one.
- Choosing the capacity on the test set: the winner’s curse of chapter [12.4](../04-evaluation-and-metrics/README.md) then inflates the reported score.
- Comparing training errors across model sizes: they always favour the bigger model.
- Sizing a dataset from a VC bound: for VC dimension 10 and 10,000 examples it guarantees a gap of 0.138 (the Rust layer prints it), far above what such models usually show. Use learning curves.
- Counting parameters as capacity: the sign of sin(ωx) has one parameter and infinite VC dimension, while networks with millions of parameters can generalize. Measure what a model can fit, for example with shuffled labels, instead of counting.
- Forgetting that the theory assumes independent examples from one fixed distribution: time-ordered or grouped data need splits that respect the order or the groups (chapter [12.4](../04-evaluation-and-metrics/README.md)), and a shift between training and production voids every guarantee.

## [L3–L4] Rust

Two crates. `slt-rs` has no dependencies: it computes the worked example’s numbers, tabulates the VC bound, and estimates Rademacher complexities with exact one-pass suprema, 24 to 28 times faster than the NumPy version. `slt-ext` reruns one repetition of the double-descent experiment with nalgebra 0.35 and reproduces NumPy’s test errors to within 7e-13, but its dense solvers are 1.2 to 38 times slower than the LAPACK routines NumPy calls. Both crates pass `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`.

### Design

- **Signs from bits.** `fill_signs` draws one 64-bit number and uses each of its bits as a sign, so a vector of 100,000 signs costs 1,563 draws.
- **Exact suprema in one pass** (the derivations layer). `threshold_sup` tracks the running minimum and maximum of the prefix sum; `interval_sup` runs Kadane’s algorithm. Both sum in `i64`, so nothing is rounded.
- **One estimator, any class.** `rademacher` takes the supremum as a closure and returns the mean with its standard error.
- **Bounds as functions.** `finite_class_realizable`, `finite_class_agnostic`, `vc_gap`, `sauer` and `massart` implement the formulas of the formal setup; the tests check them against the worked example.

### The library: `src/lib.rs`

```rust
//! Statistical learning theory, computed: exact suprema over simple classes, Monte Carlo
//! estimates of empirical Rademacher complexity, and the classical generalization bounds.
//! No dependencies.

/// SplitMix64: a small, fast generator with reproducible streams.
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform on [0, 1) with 53 random bits.
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// Standard normal by the Box-Muller transform (one of the pair is used).
    pub fn next_gaussian(&mut self) -> f64 {
        let u = 1.0 - self.next_f64();
        let v = self.next_f64();
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }

    /// Fills `signs` with independent Rademacher signs, 64 from each draw.
    pub fn fill_signs(&mut self, signs: &mut [i8]) {
        for chunk in signs.chunks_mut(64) {
            let bits = self.next_u64();
            for (k, s) in chunk.iter_mut().enumerate() {
                *s = if (bits >> k) & 1 == 1 { 1 } else { -1 };
            }
        }
    }
}

/// sup over thresholds of sum_i sigma_i h(x_i), for points sorted along a line.
/// h = +1 at or above the cut and -1 below; with `both_orientations`, also the reverse.
/// A cut after k points gives S - 2 P_k, where P_k is the k-th prefix sum and S the total.
pub fn threshold_sup(signs: &[i8], both_orientations: bool) -> i64 {
    let total: i64 = signs.iter().map(|&s| i64::from(s)).sum();
    let (mut prefix, mut lo, mut hi) = (0i64, 0i64, 0i64);
    for &s in signs {
        prefix += i64::from(s);
        lo = lo.min(prefix);
        hi = hi.max(prefix);
    }
    let one_way = total - 2 * lo;
    if both_orientations {
        one_way.max(2 * hi - total)
    } else {
        one_way
    }
}

/// sup over intervals of sum_i sigma_i h(x_i), for sorted points, h = +1 inside and -1
/// outside (the empty interval included). The sum is 2 (signs inside) - S, so the sup is
/// 2 * (maximum subarray sum, at least 0) - S: Kadane's algorithm in one pass.
pub fn interval_sup(signs: &[i8]) -> i64 {
    let (mut total, mut best, mut run) = (0i64, 0i64, 0i64);
    for &s in signs {
        let s = i64::from(s);
        total += s;
        run = (run + s).max(0);
        best = best.max(run);
    }
    2 * best - total
}

/// sup over linear functions with ||w|| <= 1 of sum_i sigma_i w.x_i = ||sum_i sigma_i x_i||,
/// for `points` stored row by row with `dim` coordinates each.
pub fn linear_sup(signs: &[i8], points: &[f64], dim: usize) -> f64 {
    let mut acc = vec![0.0; dim];
    for (&s, x) in signs.iter().zip(points.chunks_exact(dim)) {
        let s = f64::from(s);
        for (a, &v) in acc.iter_mut().zip(x) {
            *a += s * v;
        }
    }
    acc.iter().map(|a| a * a).sum::<f64>().sqrt()
}

/// A Monte Carlo estimate with its standard error.
#[derive(Debug, Clone, Copy)]
pub struct Estimate {
    pub mean: f64,
    pub std_error: f64,
}

/// Empirical Rademacher complexity (1/n) E_sigma sup_h sum_i sigma_i h(x_i), estimated from
/// `draws` sign vectors; `sup` returns the supremum for one sign vector.
pub fn rademacher<F: FnMut(&[i8]) -> f64>(
    n: usize,
    draws: usize,
    rng: &mut SplitMix64,
    mut sup: F,
) -> Estimate {
    let mut signs = vec![0i8; n];
    let (mut sum, mut sum_sq) = (0.0, 0.0);
    for _ in 0..draws {
        rng.fill_signs(&mut signs);
        let v = sup(&signs) / n as f64;
        sum += v;
        sum_sq += v * v;
    }
    let mean = sum / draws as f64;
    let var = (sum_sq / draws as f64 - mean * mean).max(0.0) * draws as f64 / (draws - 1) as f64;
    Estimate {
        mean,
        std_error: (var / draws as f64).sqrt(),
    }
}

/// Exact empirical Rademacher complexity of a class given by its labelings (+1/-1) of n
/// points, by enumerating all 2^n sign vectors. For small n only.
pub fn rademacher_exact(labelings: &[Vec<i8>]) -> f64 {
    let n = labelings[0].len();
    let mut total = 0i64;
    for mask in 0u32..(1 << n) {
        let best = labelings
            .iter()
            .map(|h| {
                h.iter()
                    .enumerate()
                    .map(|(i, &hi)| {
                        if mask >> i & 1 == 1 {
                            i64::from(hi)
                        } else {
                            -i64::from(hi)
                        }
                    })
                    .sum::<i64>()
            })
            .max()
            .expect("at least one labeling");
        total += best;
    }
    total as f64 / f64::from(1u32 << n) / n as f64
}

/// Sauer's bound on the growth function: sum_{i <= d} C(m, i).
pub fn sauer(d: u64, m: u64) -> f64 {
    let mut term = 1.0;
    let mut total = 1.0;
    for i in 1..=d.min(m) {
        term *= (m - i + 1) as f64 / i as f64;
        total += term;
    }
    total
}

/// Smallest m with (ln|H| + ln(1/delta)) / m <= epsilon: finite class, realizable case.
pub fn finite_class_realizable(size: f64, epsilon: f64, delta: f64) -> u64 {
    ((size.ln() + (1.0 / delta).ln()) / epsilon).ceil() as u64
}

/// Smallest m with sqrt((ln|H| + ln(2/delta)) / (2m)) <= epsilon: finite class, agnostic.
pub fn finite_class_agnostic(size: f64, epsilon: f64, delta: f64) -> u64 {
    ((size.ln() + (2.0 / delta).ln()) / (2.0 * epsilon * epsilon)).ceil() as u64
}

/// VC bound on the generalization gap (Mohri et al., Corollary 3.19):
/// sqrt(2 d ln(e m / d) / m) + sqrt(ln(1/delta) / (2 m)).
pub fn vc_gap(d: f64, m: f64, delta: f64) -> f64 {
    (2.0 * d * (std::f64::consts::E * m / d).ln() / m).sqrt()
        + ((1.0 / delta).ln() / (2.0 * m)).sqrt()
}

/// Massart's bound on the empirical Rademacher complexity of a finite set of labelings:
/// sqrt(2 ln(size) / n) for labelings with entries +1/-1.
pub fn massart(size: f64, n: f64) -> f64 {
    (2.0 * size.ln() / n).sqrt()
}
```

Seven tests compare both suprema with brute force on 2,400 random sign vectors of length 1 to 12, check the worked example’s 2/3 by enumeration and by prefix sums, check that a shattered set has complexity 1 and that the bounds give 153, 1,661 and 0.1307, and check the generator for balance and reproducibility.

```text
running 7 tests
test tests::bounds_match_the_worked_example ... ok
test tests::linear_sup_is_the_norm_of_the_signed_sum ... ok
test tests::one_point_intervals_have_complexity_one ... ok
test tests::shattered_set_has_rademacher_one ... ok
test tests::signs_are_balanced_and_reproducible ... ok
test tests::sups_match_brute_force ... ok
test tests::worked_example_thresholds_on_three_points ... ok
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### A program: `src/main.rs`

The program prints the worked example, a table of the VC bound, Monte Carlo estimates for the three classes of the Python layer, and the time to estimate the complexity of intervals on 100,000 points.

```rust
use slt_rs::{
    SplitMix64, finite_class_agnostic, finite_class_realizable, interval_sup, linear_sup, massart,
    rademacher, rademacher_exact, threshold_sup, vc_gap,
};
use std::time::Instant;

fn main() {
    // 1. The worked example: thresholds on three points, and the sample-size bounds.
    let thresholds = vec![
        vec![-1, -1, -1],
        vec![-1, -1, 1],
        vec![-1, 1, 1],
        vec![1, 1, 1],
    ];
    println!("worked example");
    println!(
        "  Rademacher complexity of thresholds on 3 points: {:.4} (Massart's bound {:.4})",
        rademacher_exact(&thresholds),
        massart(4.0, 3.0)
    );
    println!(
        "  |H| = 101, epsilon = delta = 0.05: realizable m = {}, agnostic m = {}",
        finite_class_realizable(101.0, 0.05, 0.05),
        finite_class_agnostic(101.0, 0.05, 0.05)
    );
    println!(
        "  VC gap, d = 1, m = 1661: {:.4}",
        vc_gap(1.0, 1661.0, 0.05)
    );

    // 2. How large the VC bound is: the gap guaranteed with probability 0.95.
    println!("\nVC bound on the gap, delta = 0.05");
    println!("         m     d = 3    d = 10   d = 100");
    for m in [1_000.0, 10_000.0, 100_000.0, 1_000_000.0] {
        println!(
            "  {:>8}  {:8.4}  {:8.4}  {:8.4}",
            m as u64,
            vc_gap(3.0, m, 0.05),
            vc_gap(10.0, m, 0.05),
            vc_gap(100.0, m, 0.05)
        );
    }

    // 3. Monte Carlo estimates, 2,000 sign vectors each.
    println!("\nempirical Rademacher complexity, 2,000 sign vectors (estimate +/- standard error)");
    println!("      n  thresholds           intervals            linear, unit norm in R^10");
    let mut rng = SplitMix64::new(2026);
    for n in [10usize, 100, 1_000, 10_000] {
        let mut points = vec![0.0; n * 10];
        for x in points.as_chunks_mut::<10>().0 {
            for v in x.iter_mut() {
                *v = rng.next_gaussian();
            }
            let norm = x.iter().map(|v| v * v).sum::<f64>().sqrt();
            x.iter_mut().for_each(|v| *v /= norm);
        }
        let thr = rademacher(n, 2000, &mut rng, |s| threshold_sup(s, true) as f64);
        let itv = rademacher(n, 2000, &mut rng, |s| interval_sup(s) as f64);
        let lin = rademacher(n, 2000, &mut rng, |s| linear_sup(s, &points, 10));
        println!(
            "  {n:>5}  {:.4} +/- {:.5}   {:.4} +/- {:.5}   {:.4} +/- {:.5}",
            thr.mean, thr.std_error, itv.mean, itv.std_error, lin.mean, lin.std_error
        );
    }

    // 4. Timing: intervals on 100,000 points, 1,000 sign vectors, best of three.
    let mut best = f64::INFINITY;
    let mut estimate = 0.0;
    for _ in 0..3 {
        let mut rng = SplitMix64::new(7);
        let start = Instant::now();
        estimate = rademacher(100_000, 1000, &mut rng, |s| interval_sup(s) as f64).mean;
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    println!("\nintervals, n = 100,000, 1,000 sign vectors: estimate {estimate:.5}; {best:.1} ms");
}
```

Output (the fourth of four runs):

```text
worked example
  Rademacher complexity of thresholds on 3 points: 0.6667 (Massart's bound 0.9614)
  |H| = 101, epsilon = delta = 0.05: realizable m = 153, agnostic m = 1661
  VC gap, d = 1, m = 1661: 0.1307

VC bound on the gap, delta = 0.05
         m     d = 3    d = 10   d = 100
      1000    0.2408    0.3735    0.8514
     10000    0.0862    0.1380    0.3471
    100000    0.0300    0.0491    0.1296
   1000000    0.0103    0.0170    0.0464

empirical Rademacher complexity, 2,000 sign vectors (estimate +/- standard error)
      n  thresholds           intervals            linear, unit norm in R^10
     10  0.5285 +/- 0.00384   0.6175 +/- 0.00398   0.3089 +/- 0.00131
    100  0.1911 +/- 0.00127   0.2302 +/- 0.00135   0.0980 +/- 0.00049
   1000  0.0614 +/- 0.00041   0.0776 +/- 0.00044   0.0308 +/- 0.00015
  10000  0.0198 +/- 0.00013   0.0251 +/- 0.00014   0.0097 +/- 0.00005

intervals, n = 100,000, 1,000 sign vectors: estimate 0.00790; 82.6 ms
```

**Reading it.** The worked example’s numbers match the hand calculation: 2/3, 153, 1,661 and 0.1307. The table shows how much data the worst-case guarantee asks for: with VC dimension 10 the guaranteed gap is 0.374 at 1,000 examples and still 0.017 at a million, and with VC dimension 100 it is 0.851 at 1,000 examples, nearly vacuous. The Monte Carlo estimates agree with the Python layer’s to within about two standard errors (the two use different random generators), and for intervals on 100,000 points both give 0.0079.

### The library route: nalgebra

`slt-ext` reads the training set, test set and random features that `double_descent.py` saved for its first repetition, fits the minimum-norm least-squares solution with nalgebra’s SVD, and compares the test errors with NumPy’s. It then times the primal and dual ridge solves and the SVD on random data with 500 rows.

```rust
//! The double-descent fit and the primal and dual ridge solves with nalgebra 0.35, checked
//! against the NumPy results that double_descent.py saved.

use nalgebra::{DMatrix, DVector};
use slt_rs::SplitMix64;
use std::{error::Error, fs, time::Instant};

type Rows = Vec<Vec<f64>>;

fn read_csv(path: &str, header: bool) -> Result<Rows, Box<dyn Error>> {
    let text = fs::read_to_string(path)?;
    let mut rows = Vec::new();
    for line in text.lines().skip(usize::from(header)) {
        let row = line
            .split(',')
            .map(str::parse::<f64>)
            .collect::<Result<Vec<_>, _>>()?;
        rows.push(row);
    }
    Ok(rows)
}

/// Splits rows of (z1..z5, y) into a matrix of inputs and a vector of targets.
fn inputs_and_target(rows: &Rows) -> (DMatrix<f64>, DVector<f64>) {
    let d = rows[0].len() - 1;
    let z = DMatrix::from_fn(rows.len(), d, |i, j| rows[i][j]);
    let y = DVector::from_fn(rows.len(), |i, _| rows[i][d]);
    (z, y)
}

/// Random Fourier features sqrt(2/p) cos(z . w_j + b_j) for the first p rows of `wb`.
fn features(z: &DMatrix<f64>, wb: &Rows, p: usize) -> DMatrix<f64> {
    let d = z.ncols();
    let w = DMatrix::from_fn(p, d, |j, k| wb[j][k]);
    let mut f = z * w.transpose();
    let scale = (2.0 / p as f64).sqrt();
    for (j, mut col) in f.column_iter_mut().enumerate() {
        let b = wb[j][d];
        col.iter_mut().for_each(|v| *v = scale * (*v + b).cos());
    }
    f
}

/// Least squares by SVD: the minimum-norm solution when there are more columns than rows.
/// Singular values below eps * max(n, p) * s_max count as zero, as in NumPy's lstsq.
fn min_norm(f: &DMatrix<f64>, y: &DVector<f64>) -> DVector<f64> {
    let svd = f.clone().svd(true, true);
    let cutoff = f64::EPSILON * f.nrows().max(f.ncols()) as f64 * svd.singular_values.max();
    svd.solve(y, cutoff).expect("U and V were computed")
}

fn mse(f: &DMatrix<f64>, coef: &DVector<f64>, y: &DVector<f64>) -> f64 {
    (f * coef - y).norm_squared() / y.len() as f64
}

fn primal(x: &DMatrix<f64>, y: &DVector<f64>, lam: f64) -> DVector<f64> {
    let p = x.ncols();
    let a = x.transpose() * x + DMatrix::<f64>::identity(p, p) * lam;
    a.cholesky()
        .expect("positive definite")
        .solve(&(x.transpose() * y))
}

fn dual(x: &DMatrix<f64>, y: &DVector<f64>, lam: f64) -> DVector<f64> {
    let n = x.nrows();
    let a = x * x.transpose() + DMatrix::<f64>::identity(n, n) * lam;
    x.transpose() * a.cholesky().expect("positive definite").solve(y)
}

fn best_of_three<T>(mut f: impl FnMut() -> T) -> f64 {
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let start = Instant::now();
        std::hint::black_box(f());
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    best
}

fn main() -> Result<(), Box<dyn Error>> {
    // 1. One repetition of the double-descent experiment, against NumPy.
    let (z, y) = inputs_and_target(&read_csv("../python/dd_train.csv", false)?);
    let (z_test, y_test) = inputs_and_target(&read_csv("../python/dd_test.csv", false)?);
    let wb = read_csv("../python/dd_features.csv", false)?;
    println!("double descent, one repetition: nalgebra SVD against NumPy lstsq");
    println!("     p   train MSE     test MSE   NumPy test MSE   relative difference");
    for r in read_csv("../python/dd_reference.csv", true)? {
        let p = r[0] as usize;
        let f = features(&z, &wb, p);
        let coef = min_norm(&f, &y);
        let train = mse(&f, &coef, &y);
        let test = mse(&features(&z_test, &wb, p), &coef, &y_test);
        println!(
            "  {p:>4}  {train:10.3e}  {test:11.6}  {:15.6}  {:20.1e}",
            r[2],
            (test - r[2]).abs() / r[2]
        );
    }

    // 2. Ridge with n = 500 rows: primal, dual and SVD, best of three, one thread.
    println!("\nridge, n = 500, lambda = 0.001: milliseconds, best of three");
    println!("      p    primal      dual       SVD   max |primal - dual|");
    let mut rng = SplitMix64::new(6);
    let n = 500;
    for p in [250usize, 500, 1000, 2000, 4000] {
        let scale = 1.0 / (p as f64).sqrt();
        let x = DMatrix::from_fn(n, p, |_, _| rng.next_gaussian() * scale);
        let yr = DVector::from_fn(n, |_, _| rng.next_gaussian());
        let t_dual = best_of_three(|| dual(&x, &yr, 1e-3));
        let t_svd = best_of_three(|| min_norm(&x, &yr));
        if p <= 2000 {
            let diff = (primal(&x, &yr, 1e-3) - dual(&x, &yr, 1e-3)).amax();
            let t_primal = best_of_three(|| primal(&x, &yr, 1e-3));
            println!("  {p:>5} {t_primal:9.1} {t_dual:9.1} {t_svd:9.1}   {diff:.1e}");
        } else {
            println!("  {p:>5} {:>9} {t_dual:9.1} {t_svd:9.1}", "-");
        }
    }
    Ok(())
}
```

Output (the fourth of four runs):

```text
double descent, one repetition: nalgebra SVD against NumPy lstsq
     p   train MSE     test MSE   NumPy test MSE   relative difference
    50    6.885e-2     0.600076         0.600076               6.8e-13
    90    9.889e-4     2.675129         2.675129               6.7e-13
   110   4.672e-30     0.751270         0.751270               3.6e-13
   200   3.730e-30     0.384292         0.384292               5.4e-13
  2000   6.647e-30     0.268185         0.268185               2.6e-13

ridge, n = 500, lambda = 0.001: milliseconds, best of three
      p    primal      dual       SVD   max |primal - dual|
    250       1.8       6.7      41.9   3.0e-12
    500       8.8       9.0     245.2   3.3e-12
   1000      74.2      13.5     584.3   3.0e-12
   2000     526.9      23.7    1223.8   2.3e-12
   4000         -      57.9    5522.5
```

**Reading it.**

- nalgebra’s SVD reproduces NumPy’s test errors to within 7e-13 at all five feature counts, including 90 and 110, either side of the interpolation threshold, where the systems are badly conditioned. From 110 features on, the training error is about 1e-29: the fit passes through every training point.
- The primal and dual ridge solutions agree to 3.3e-12, as the push-through identity of the scale layer says they must.
- The primal solve grows with p³ and the dual with n²p: at 2,000 features the dual is 22 times faster here, and at 4,000 the primal was not worth timing.

### Performance

One thread on a two-core Intel Xeon at 2.3 GHz, the range over four runs of each program; every time is the best of three calls within a run. NumPy calls OpenBLAS and LAPACK, limited to one thread by threadpoolctl. The Python and Rust programs generate their random data with different generators, so the problems are alike but not identical.

| Task | Python | Rust |
| --- | --- | --- |
| Rademacher complexity of intervals, 100,000 points, 1,000 sign vectors | NumPy prefix sums 1,984–2,275 ms | `slt-rs` 82–83 ms |
| Ridge, 500 × 1,000: primal / dual | 25–30 ms / 7.0–8.5 ms | nalgebra 63–94 ms / 13–15 ms |
| Ridge, 500 × 2,000: primal / dual | 146–169 ms / 11–14 ms | nalgebra 527–840 ms / 23–27 ms |
| Ridge, 500 × 4,000: dual | 19–21 ms | nalgebra 58–65 ms |
| Minimum norm by SVD, 500 × 1,000 | `lstsq` 47–56 ms | nalgebra 584–745 ms |
| Minimum norm by SVD, 500 × 4,000 | `lstsq` 161–187 ms | nalgebra 5,408–6,147 ms |

**Reading it.** The Rademacher estimate is a loop that NumPy can only express by building 100 × 100,000 arrays of float signs and scanning them twice; Rust streams 8-bit signs through one pass and is 24 to 28 times faster. Dense linear algebra goes the other way: OpenBLAS and LAPACK use blocked kernels tuned for the processor. Comparing each run with the same run of `timings.py`, they beat nalgebra by 1.2 to 6 times on products and Cholesky factorizations, the gap widening with p, and by 5 to 38 times on the SVD. nalgebra is built for small and fixed-size matrices; for large dense problems in Rust, a library built on blocked kernels or on LAPACK itself is the better tool. `timings.py` is listed in the scale layer.

## [L4] Theory and proofs

The derivations gave upper bounds. This layer collects the results that make them a theory: a class can be learned exactly when its VC dimension is finite; the sample sizes cannot be improved except in their constants; no learner is best on every problem; model selection has a bound of its own; and stability bounds the gap without counting hypotheses at all.

### 1. The fundamental theorem of PAC learning

For binary classification with the 0–1 loss, the following are equivalent (Blumer, Ehrenfeucht, Haussler and Warmuth, 1989; Shalev-Shwartz and Ben-David, 2014, chapter 6):

1. H has the uniform convergence property: the largest gap |R(h) − R̂\_S(h)| over H goes to 0 in probability as m grows, at a rate that does not depend on D.
2. Empirical risk minimization learns H in the agnostic sense.
3. H is agnostically PAC learnable.
4. H is PAC learnable in the realizable case.
5. H has a finite VC dimension.

The sample sizes are pinned down to constant factors. With d the VC dimension and constants C₁, C₂ that do not depend on H:

```math
\begin{aligned}
&\text{agnostic:} && C_1\,\frac{d + \ln(1/\delta)}{\varepsilon^2} \le m(\varepsilon,\delta) \le C_2\,\frac{d + \ln(1/\delta)}{\varepsilon^2} \\
&\text{realizable:} && C_1\,\frac{d + \ln(1/\delta)}{\varepsilon} \le m(\varepsilon,\delta) \le C_2\,\frac{d\ln(1/\varepsilon) + \ln(1/\delta)}{\varepsilon}
\end{aligned}
```

For the realizable case Hanneke (2016) closed the remaining gap with a learner, not plain ERM, that needs only C(d + ln(1/δ))/ε examples. The proof of 5 ⇒ 1 is the derivations layer (Sauer–Shelah, Massart, the Rademacher bound); 1 ⇒ 2 ⇒ 3 ⇒ 4 follow from the definitions; 4 ⇒ 5 is the no-free-lunch argument below.

### 2. Lower bounds

The rates cannot be beaten by any algorithm. For VC dimension d > 1 and any learner (Mohri, Rostamizadeh and Talwalkar, 2018):

- Realizable: some distribution D and target in H make the learner’s error exceed (d − 1)/(32m) with probability at least 1/100.
- Agnostic: some D makes the excess risk over the best h in H exceed √(d/(320m)) with probability at least 1/64.

The upper and lower rates match, √(d/m) up to a logarithm in the agnostic case, but the constants do not: at d = 10 and m = 10,000 the VC bound guarantees a gap of 0.138 while the lower bound shows only that no learner can guarantee an excess risk below 0.0018. The truth for a given problem can be anywhere in between, which is one reason bounds are not used to size datasets.

### 3. No free lunch

*Theorem* (Shalev-Shwartz and Ben-David, 2014, Theorem 5.1). Let A be any learner for binary classification with the 0–1 loss over a domain X, and m < |X|/2. Then there is a distribution D over X × {0, 1} such that some function f has R\_D(f) = 0, yet with probability at least 1/7 over S \~ D^m, R\_D(A(S)) ≥ 1/8.

*Proof sketch.* Take 2m points of X, put D uniform on them, and consider all 2^{2m} labelings as possible targets. A sample of m draws contains at most m of the 2m points, so a test point is unseen with probability at least 1/2. On an unseen point the labeling, averaged over all targets, is a fair coin independent of everything A saw, so A errs with probability 1/2 there. The expected error, averaged over targets, is therefore at least 1/4, so some single target has expected error at least 1/4; an error in \[0, 1\] with mean at least 1/4 exceeds 1/8 with probability at least (1/4 − 1/8)/(1 − 1/8) = 1/7.

If H shatters arbitrarily large sets, the argument runs inside H, so a class of infinite VC dimension is not PAC learnable: 4 ⇒ 5 above. Wolpert (1996) gave the averaged form: over all target functions weighted equally, every algorithm has the same expected error off the training set. The lesson is that generalization needs prior knowledge. Restricting the class, or preferring some hypotheses to others, is what makes learning possible, and the restriction is only as good as its fit to the problem (the approximation error).

### 4. Choosing among classes

*Structural risk minimization.* Take nested classes H₁ ⊂ H₂ ⊂ … with VC dimensions d₁ < d₂ < …, give class k a share w\_k of the failure probability with Σ w\_k = 1 (for example w\_k = 6/(π²k²)), and choose the class and hypothesis that minimize R̂\_S(h) + gap(d\_k, m, w\_kδ). The union bound over k makes all the bounds hold at once, at the price of ln(1/w\_k) inside each.

*Validation.* Holding out m\_val examples and choosing among K trained models is a finite class of size K on fresh data, so the chosen model’s held-out error is within √((ln K + ln(2/δ))/(2m\_val)) of its true error, whatever the capacity of the classes the models came from. This is why validation and cross-validation work where VC bounds are vacuous: they pay for the number of candidates, not for their complexity. The winner’s curse of chapter [12.4](../04-evaluation-and-metrics/README.md) is the same union bound seen from the other side.

### 5. Stability: bounds without counting hypotheses

An algorithm A has *uniform stability* β if replacing any one of the m training examples changes its loss on every point by at most β (Bousquet and Elisseeff, 2002). Stability bounds the expected gap directly. Let S^(i) be S with example zᵢ replaced by a fresh z′ from D. By symmetry, the true risk of A(S) is the expected loss of A(S^(i)) on zᵢ, a point it never saw, while the empirical risk is the expected loss of A(S) on zᵢ, a point it trained on:

```math
\mathbb{E}_S\big[R(A(S)) - \widehat R_S(A(S))\big] = \mathbb{E}_{S,z'}\Big[\ell\big(A(S^{(i)}), z_i\big) - \ell\big(A(S), z_i\big)\Big] \le \beta
```

With McDiarmid’s inequality, for a loss in \[0, M\], with probability at least 1 − δ: R(A(S)) ≤ R̂\_S(A(S)) + 2β + (4mβ + M)√(ln(1/δ)/(2m)). The bound is useful when β shrinks like 1/m, as it does for regularized least squares and support vector machines with a penalty of fixed strength: the stronger the penalty, the more stable the algorithm. Stability depends on the algorithm, not on the size of the class it searches, which makes it the natural tool for explaining why a regularized or early-stopped learner generalizes even when its class is enormous.

### 6. What this chapter’s numbers say about the theory

- The Rademacher estimates for linear functions of norm at most 1 match the bound 1/√n almost exactly (`capacity.py`): for simple classes, data-dependent bounds can be tight.
- For thresholds and intervals, the bounds from the growth function are 1.4 to 2.4 times the estimated complexities, and the VC bound adds more slack on top: the price of covering every distribution.
- Cover’s count predicts the random-label experiment within sampling error: a linear model on n points fits half of all labelings when its number of coefficients is n/2. Capacity measured by what a model can fit, not by its parameter count, is the idea that the frontier layer develops.

## [L4] At scale and in production

Two things change when a model has more parameters than there are training examples. The linear algebra changes: the p × p system becomes the wrong one to solve. And the statistics change: past the point where the model can fit every training example, test error can fall again.

### Primal or dual

Ridge regression has two forms with the same answer:

```math
\hat w = (X^\top X + \lambda I_p)^{-1} X^\top y = X^\top (X X^\top + \lambda I_n)^{-1} y
```

The identity follows from Xᵀ(XXᵀ + λI) = (XᵀX + λI)Xᵀ: multiply on the left by (XᵀX + λI)⁻¹ and on the right by (XXᵀ + λI)⁻¹. The primal form costs O(np² + p³), the dual O(n²p + n³), so solve the smaller system. As λ → 0 with p > n, the dual tends to Xᵀ(XXᵀ)⁻¹y, the minimum-norm solution among the many that fit the training data exactly; the SVD reaches the same answer more stably. The dual needs only the n × n matrix of inner products between examples, which is the kernel trick of chapter [12.7](../07-svms-and-kernel-methods/README.md) in miniature.

```python
"""Two timings for the scale layer, on one thread.

1. Ridge regression with n = 500 rows and p = 250 to 4,000 features, solved three ways:
   the primal form (p x p system), the dual form (n x n system) and SVD-based lstsq
   (minimum norm, no penalty). Primal and dual give the same coefficients.
2. The empirical Rademacher complexity of intervals on 100,000 points, estimated from 1,000
   sign vectors with NumPy prefix sums (the Rust crate slt-rs does the same).
Each time is the best of three calls.
"""

import time
from collections.abc import Callable
from functools import partial

import numpy as np
from threadpoolctl import threadpool_limits


def best_of_three(fn: Callable[[], object]) -> float:
    times = []
    for _ in range(3):
        start = time.perf_counter()
        fn()
        times.append(time.perf_counter() - start)
    return min(times) * 1000


def primal(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    return np.linalg.solve(x.T @ x + lam * np.eye(x.shape[1]), x.T @ y)


def dual(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    return x.T @ np.linalg.solve(x @ x.T + lam * np.eye(x.shape[0]), y)


def interval_rademacher(n: int, draws: int, seed: int) -> float:
    rng = np.random.default_rng(seed)
    total = 0.0
    for _ in range(draws // 100):
        s = rng.choice(np.array([-1.0, 1.0]), size=(100, n))
        prefix = np.concatenate([np.zeros((100, 1)), np.cumsum(s, axis=1)], axis=1)
        best = np.max(prefix - np.minimum.accumulate(prefix, axis=1), axis=1)
        total += float(np.sum(2 * best - prefix[:, -1]))
    return total / draws / n


rng = np.random.default_rng(6)
N, LAM = 500, 1e-3
with threadpool_limits(limits=1):
    print(f"1. Ridge, n = {N}, lambda = {LAM}: milliseconds, best of three")
    print("      p    primal      dual     lstsq   max |primal - dual|")
    for p in (250, 500, 1000, 2000, 4000):
        x = rng.normal(size=(N, p)) / np.sqrt(p)
        y = rng.normal(size=N)
        diff = float(np.max(np.abs(primal(x, y, LAM) - dual(x, y, LAM))))
        t_primal = best_of_three(partial(primal, x, y, LAM))
        t_dual = best_of_three(partial(dual, x, y, LAM))
        t_lstsq = best_of_three(partial(np.linalg.lstsq, x, y, rcond=None))
        print(f"  {p:5d} {t_primal:9.1f} {t_dual:9.1f} {t_lstsq:9.1f}   {diff:.1e}")

    print("\n2. Rademacher complexity of intervals, n = 100,000, 1,000 sign vectors")
    estimate = interval_rademacher(100_000, 1000, seed=7)
    t_rad = best_of_three(partial(interval_rademacher, 100_000, 1000, seed=7))
    print(f"  estimate {estimate:.5f}; NumPy {t_rad:.1f} ms")
```

Output (the fourth of four runs; Intel Xeon at 2.3 GHz, one thread):

```text
1. Ridge, n = 500, lambda = 0.001: milliseconds, best of three
      p    primal      dual     lstsq   max |primal - dual|
    250       1.5       5.4       9.2   2.6e-12
    500       6.6       6.3      33.9   1.8e-12
   1000      30.4       8.4      55.2   1.4e-12
   2000     169.0      13.5      83.5   1.5e-12
   4000    1017.1      21.1     186.8   9.4e-13

2. Rademacher complexity of intervals, n = 100,000, 1,000 sign vectors
  estimate 0.00788; NumPy 1984.2 ms
```

**Reading it.** Over four runs the primal solve takes 1.2–1.5 ms at 250 features and 930–1,019 ms at 4,000, growing with p³; the dual takes 4.3–5.4 ms and 18.8–21.1 ms, growing far more slowly because its n × n system stays the same size. They cross at p = n = 500, and at 4,000 features the dual is about 50 times faster, with coefficients that agree to 1e-12. SVD-based `lstsq`, at 161–187 ms for 4,000 features, costs more than the dual but needs no penalty and copes with rank deficiency, which matters next.

### Double descent: `double_descent.py`

A regression with 100 training points and five inputs, fitted by least squares on p random Fourier features, for p from 5 to 10,000. Below p = 100 there is a unique least-squares fit; from p = 100 on there are infinitely many fits with zero training error, and `lstsq` returns the one with the smallest coefficient norm. A tiny ridge penalty runs alongside. Each p is repeated 20 times with fresh data and features, and medians are reported because the test errors near p = 100 have heavy tails.

```python
"""Double descent with random Fourier features and minimum-norm least squares.

Inputs z in R^5 are standard normal; the target is tanh(2 z1) + 0.5 z2 z3 plus noise of
standard deviation 0.1. The model is linear in p random features
phi_j(z) = sqrt(2/p) cos(w_j . z + b_j), w_j ~ N(0, I), b_j ~ U(0, 2 pi), fitted to n = 100
training points by least squares; when p >= n, lstsq returns the minimum-norm solution among
the many that fit the training data exactly. A small ridge penalty is fitted alongside.
20 repetitions with fresh data and features; test error on 2,000 points.
Writes double_descent.csv for the chart and dd_train.csv, dd_test.csv, dd_features.csv and
dd_reference.csv (one repetition) for the Rust crate slt-ext.
"""

import numpy as np

rng = np.random.default_rng(5)
N, N_TEST, DIM, SIGMA, REPS, RIDGE = 100, 2000, 5, 0.1, 20, 1e-3
PS = [5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100, 105, 110, 120, 150, 200, 300, 500]
PS += [1000, 2000, 5000, 10_000]
RUST_PS = [50, 90, 110, 200, 2000]


def target(z: np.ndarray) -> np.ndarray:
    return np.tanh(2 * z[:, 0]) + 0.5 * z[:, 1] * z[:, 2]


def features(z: np.ndarray, w: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.sqrt(2 / w.shape[0]) * np.cos(z @ w.T + b)


def ridge(f: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """Ridge in whichever form is smaller: p x p (primal) or n x n (dual)."""
    n, p = f.shape
    if p <= n:
        return np.linalg.solve(f.T @ f + lam * np.eye(p), f.T @ y)
    return f.T @ np.linalg.solve(f @ f.T + lam * np.eye(n), y)


results: dict[int, list[tuple[float, float, float, float]]] = {p: [] for p in PS}
for rep in range(REPS):
    z, z_test = rng.normal(size=(N, DIM)), rng.normal(size=(N_TEST, DIM))
    y = target(z) + rng.normal(0, SIGMA, N)
    y_test = target(z_test) + rng.normal(0, SIGMA, N_TEST)
    w_all = rng.normal(size=(max(PS), DIM))
    b_all = rng.uniform(0, 2 * np.pi, max(PS))
    for p in PS:
        f, f_test = (
            features(z, w_all[:p], b_all[:p]),
            features(z_test, w_all[:p], b_all[:p]),
        )
        coef = np.linalg.lstsq(f, y, rcond=None)[0]
        coef_ridge = ridge(f, y, RIDGE)
        results[p].append(
            (
                float(np.mean((f @ coef - y) ** 2)),
                float(np.mean((f_test @ coef - y_test) ** 2)),
                float(np.mean((f_test @ coef_ridge - y_test) ** 2)),
                float(np.linalg.norm(coef)),
            )
        )
    if rep == 0:
        np.savetxt("dd_train.csv", np.column_stack([z, y]), delimiter=",", fmt="%.17g")
        np.savetxt(
            "dd_test.csv", np.column_stack([z_test, y_test]), delimiter=",", fmt="%.17g"
        )
        np.savetxt(
            "dd_features.csv",
            np.column_stack([w_all[: max(RUST_PS)], b_all[: max(RUST_PS)]]),
            delimiter=",",
            fmt="%.17g",
        )
        with open("dd_reference.csv", "w") as ref:
            ref.write("p,train_mse,test_mse\n")
            ref.writelines(
                f"{p},{results[p][0][0]:.12g},{results[p][0][1]:.12g}\n"
                for p in RUST_PS
            )

print(f"n = {N} training points, {REPS} repetitions; medians over repetitions")
print("      p  train MSE  test MSE (min norm)  mean      ridge 1e-3   ||coef||")
rows = []
for p in PS:
    a = np.array(results[p])
    med = np.median(a, axis=0)
    rows.append((p, med[0], med[1], med[2], med[3]))
    print(
        f"  {p:5d}  {med[0]:9.4f}  {med[1]:19.4f}  {a[:, 1].mean():8.3g}"
        f"  {med[2]:11.4f}  {med[3]:9.1f}"
    )

under = min((r for r in rows if r[0] < N), key=lambda r: r[2])
print(f"best below the threshold: p = {under[0]}, test MSE {under[2]:.4f}")
print(f"at the threshold p = n = {N}: test MSE {rows[PS.index(N)][2]:.4f}")
print(f"at p = {PS[-1]}: test MSE {rows[-1][2]:.4f}; noise floor {SIGMA**2:.4f}")

with open("double_descent.csv", "w") as out:
    out.write("p,train_mse,test_mse,test_mse_ridge,coef_norm\n")
    out.writelines(
        f"{p},{tr:.5f},{te:.5f},{ri:.5f},{nm:.3f}\n" for p, tr, te, ri, nm in rows
    )
```

Output:

```text
n = 100 training points, 20 repetitions; medians over repetitions
      p  train MSE  test MSE (min norm)  mean      ridge 1e-3   ||coef||
      5     0.8078               0.8860     0.848       0.8860        0.8
     10     0.6490               0.8060     0.793       0.8059        1.8
     20     0.5084               0.7858     0.788       0.7856        3.5
     30     0.3318               0.7345     0.743       0.7338        5.7
     40     0.2026               0.7661     0.793       0.7648        7.5
     50     0.1209               0.7945     0.786       0.7873        9.9
     60     0.0643               0.8913       0.9       0.8780       12.8
     70     0.0341               0.9956         1       0.9291       16.9
     80     0.0188               1.1603      1.25       0.8784       21.1
     90     0.0056               2.4845      2.74       0.9343       36.6
     95     0.0022               3.1477      3.85       0.9309       40.4
    100     0.0000              31.9555       195       0.9327      141.5
    105     0.0000               2.7780      6.32       0.7513       36.7
    110     0.0000               1.7406      1.91       0.7298       27.5
    120     0.0000               1.1807      1.19       0.7173       18.4
    150     0.0000               0.5841     0.587       0.5125       12.5
    200     0.0000               0.4037      0.41       0.3938       10.2
    300     0.0000               0.3423     0.333       0.3292        8.8
    500     0.0000               0.2892     0.292       0.2867        8.2
   1000     0.0000               0.2610     0.271       0.2574        7.8
   2000     0.0000               0.2575      0.26       0.2560        7.6
   5000     0.0000               0.2518     0.256       0.2498        7.5
  10000     0.0000               0.2545     0.255       0.2545        7.4
best below the threshold: p = 30, test MSE 0.7345
at the threshold p = n = 100: test MSE 31.9555
at p = 10000: test MSE 0.2545; noise floor 0.0100
```

**Reading it.**

- Below the threshold the classical U appears: test error falls from 0.886 at 5 features to 0.7345 at 30, then rises as the fit starts to chase noise.
- At p = n = 100 the feature matrix is square and nearly singular, the coefficient norm jumps to 141.5, and the median test error to 32.0 (the mean, 195, is pulled up by a few repetitions far worse still). Training error has just reached zero.
- Past the threshold the test error falls again: 0.404 at 200 features, 0.261 at 1,000 and about 0.25 from 5,000 on, a third of the best classical model's 0.7345. The coefficient norm falls too, from 141.5 to 7.4: with more features, an interpolating solution with a smaller norm exists, and the minimum-norm solution finds it. Capacity measured by the norm shrinks while the parameter count grows.
- A ridge penalty of 0.001 removes the peak (0.933 at p = 100) and, beyond 150 features, gives almost the same error as the minimum-norm fit. Where the peak appears, it is a symptom of solving a nearly singular system without regularization.

![Past the interpolation threshold, test error falls to a third of the best small model. double_descent.csv from double_descent.py · p from 5 to 10,000 · medians of 20 repetitions · n = 100](images/4-past-the-interpolation-threshold-test-error.png)

*double\_descent.csv from double\_descent.py · p from 5 to 10,000 · medians of 20 repetitions · n = 100*

### Data, models and compute at scale

- With large test sets the gap between training and test error can be measured directly and precisely (chapter [12.4](../04-evaluation-and-metrics/README.md)), so production decisions rest on measured curves, not on bounds.
- Learning curves at scale are often close to power laws in the amount of data and the model size; the frontier layer cites the scaling-law studies that fit them for language models and use them to split a compute budget between parameters and data.
- Every guarantee in this chapter assumes that training and production data come from one fixed distribution. Drift breaks that assumption without any warning from the training metrics, so monitor inputs and outcomes after deployment (Part XVIII).
- A model that can fit random labels can also memorize individual training records. That is a privacy risk as well as a statistical one: a model's capacity to memorize is something to measure before it is trained on personal data.

## [L5] Architecture and trade-offs

Learning theory rarely gives an engineer a number to build to. It gives the shape of the answers: what more data, more capacity or more tuning will buy, how to choose among models without fooling yourself, and which guarantees still hold once a model meets real traffic.

### From symptom to change

| Symptom | Diagnosis | Change | Why it works |
| --- | --- | --- | --- |
| Training and validation error both high and close | High bias: the class cannot express the pattern | Richer features or model, weaker penalty | Lowers the approximation error |
| Large gap that narrows with more data | High variance: too little data for the capacity | More data, a stronger penalty, averaging models, data augmentation | The gap grows with capacity and shrinks with data |
| Large gap that does not narrow with more data | Leakage, a split that mixes groups or times, or training and validation data from different sources | Audit the split and the data | No bound applies when the examples are not independent draws from one distribution |
| Training error zero, validation error good | Interpolation that happens to be benign | Keep it, but confirm on an untouched test set and check calibration | Overparameterized models can fit every point and still generalize |
| Validation error spikes as the parameter count nears the number of examples | The interpolation threshold of double descent | A little regularization, or a model well past the threshold | The spike is the variance of a nearly singular fit |

### Buying data or capacity

The bounds say the gap behaves like √(capacity/m): four times the data halves it, and doubling the capacity costs a factor of √2 in the gap while lowering the approximation error. Learning curves measured at a few training-set sizes and extrapolated, usually as a power law, turn this into an estimate of what more data is worth before anyone pays to label it. Measure the curve for the model you will actually ship: its slope differs between model families and between problems.

### Model selection is a budget

Every choice made on the validation set spends from it. Choosing the best of K candidates on m\_val examples carries an optimism that grows like √(ln K/m\_val), the union bound of the theory layer and the winner’s curse of chapter [12.4](../04-evaluation-and-metrics/README.md). A large hyperparameter sweep on a small validation set overfits the validation set. Keep a final test set that no choice has touched, use nested cross-validation when data are scarce, and record how many configurations were tried alongside the score of the one that won.

### Which guarantees survive deployment

| Guarantee | What it needs | Holds in production when |
| --- | --- | --- |
| Hoeffding interval for test error (chapter [12.4](../04-evaluation-and-metrics/README.md)) | A test set untouched by training and selection | Production data come from the same distribution as the test set |
| VC and Rademacher bounds | Independent, identically distributed training data and a class fixed before seeing them | Rarely tight enough to use; they justify capacity control rather than certify a model |
| Stability bounds | A stable, usually regularized, algorithm | As for the VC bounds |
| A measured learning curve | Enough held-out data at each size | Until the data or the model family changes |

All of them assume that the future looks like the past. When the input distribution drifts, the training and test errors say nothing about production error, so the guarantees have to be backed by monitoring of inputs and outcomes after launch.

### Engineering defaults that follow

- Regularize by default and tune the strength by cross-validation; an unregularized least-squares fit near p = n is the worst place to be.
- Solve in the smaller dimension: the primal form when examples outnumber features, the dual or a kernel method when features outnumber examples.
- Run a random-label test on any new model family before trusting its training curves: it measures how much the model can memorize.
- Version the data split together with the model, so that a leak can be traced, and keep the features computed identically in training and serving.

### When theory and practice disagree

For large neural networks, uniform bounds are vacuous: the VC dimension grows with the number of parameters, which exceeds the number of examples, and such networks can fit random labels (Zhang and colleagues, 2017). Yet they predict well. The practical stance is to treat the bounds as explanations of trends (more data helps, capacity must be controlled, choices on the validation set cost something) and to measure generalization directly. The frontier layer covers the theories that try to close the gap.

## [L6] Frontier

Modern models broke the classical picture in three ways: they fit their training data exactly and still generalize, they get better as they grow past the point where they can fit anything, and the bounds that should explain this are vacuous for them. This layer follows the main lines of work that try to repair the theory.

### Fitting noise, and generalizing anyway

Zhang, Bengio, Hardt, Recht and Vinyals (2017) trained standard convolutional networks with stochastic gradient descent on CIFAR-10 and ImageNet with the labels replaced by random ones, and the networks fitted them perfectly, with test accuracy at chance. The same architectures trained on the true labels generalize well. Any capacity measure that depends only on the class of networks gives the same value in both cases, so it cannot explain the difference; explicit regularization did not change the picture qualitatively. Whatever explains generalization must depend on the data and on the training algorithm. The random-label test in this chapter’s In practice layer is the small version of their experiment.

### Double descent

Belkin, Hsu, Ma and Mandal (2019) named the curve that the scale layer measured: test error follows the classical U while the model cannot fit the training data, peaks at the interpolation threshold, and falls again beyond it, often below the bottom of the U. They found it in random-feature models, decision-tree ensembles and two-layer networks. Nakkiran and colleagues (2020) found it in convolutional networks, ResNets and transformers, as a function of model size and also of training time, and identified regimes where more training data makes the test error worse, because it moves the threshold onto the model being trained.

### Why interpolation can be benign

For linear regression the mechanism is now understood. Hastie, Montanari, Rosset and Tibshirani (2022) computed the exact limiting risk of minimum-norm (“ridgeless”) least squares when p and n grow together, for linear features and for features made by a random one-layer network, a random-feature model like the scale layer’s, recovering the peak at p = n and the descent beyond it. Bartlett, Long, Lugosi and Tsigler (2020) characterized when a minimum-norm interpolator of noisy data predicts nearly as well as possible: the data covariance must have a few important directions that carry the signal and many unimportant ones, many more than the number of examples, that absorb the noise with small effect on predictions. Overparameterization is not a hazard to be tolerated there; it is required.

The common thread is *implicit regularization*: among the many solutions that fit the data, the algorithm picks a particular one, here the one with the smallest norm, and the norm, not the parameter count, controls generalization. The scale layer showed exactly this: the coefficient norm fell from 141.5 to 7.4 as the features grew from 100 to 10,000, and the test error fell with it.

### Bounds that are not vacuous

PAC-Bayes bounds (McAllester, 1999) replace the size of the class with the Kullback–Leibler divergence between a *posterior* distribution over hypotheses, chosen after seeing the data, and a *prior* chosen before. Dziugaite and Roy (2017) optimized such a bound directly for stochastic neural networks on MNIST and obtained the first numerically nonvacuous generalization bounds for networks with millions of parameters trained on tens of thousands of examples. The bounds reward solutions that sit in wide regions of low training error, linking them to the old intuition about flat minima.

Which capacity measures actually predict generalization was tested at scale by Jiang and colleagues (2020): more than 40 measures from theory and practice, on over 10,000 convolutional networks trained with systematically varied hyperparameters. Some measures failed surprisingly in controlled experiments, and a few looked promising; none yet explains generalization on its own.

### Scaling laws

Where the theory gives shapes, large-scale experiments now give curves. Kaplan and colleagues (2020) found that the test loss of transformer language models follows power laws in model size, dataset size and training compute, with some trends spanning more than seven orders of magnitude, and used them to split a compute budget. Hoffmann and colleagues (2022) refitted the laws on over 400 models from 70 million to over 16 billion parameters and found that model size and training tokens should grow in equal proportion; their 70-billion-parameter Chinchilla, trained on 1.4 trillion tokens with the same compute as the 280-billion-parameter Gopher, outperformed it. These are learning curves, the practical tool of the In practice layer, measured at the largest scale and used to plan spending.

### Open questions

- A bound that is both nonvacuous and explanatory for networks trained in the usual way, without randomizing or compressing them first.
- What exactly the implicit bias of stochastic gradient descent is for deep, nonlinear networks, beyond the minimum-norm solution of the linear case.
- Why scaling laws take the form of power laws, what sets their exponents, and when they stop holding.
- Learning theory for data that are not independent draws from one distribution: drifting traffic, data generated by earlier models, and models whose own outputs shape what they observe next.

## Summary

A model generalizes when what it learned from its sample holds for the population. Learning theory explains when that can be guaranteed: the gap between training and true error is controlled by the capacity of the class searched, measured by the VC dimension or the Rademacher complexity, against the number of examples. The guarantees are worst-case and often loose; modern overparameterized models generalize for reasons, such as implicit regularization, that the classical bounds do not capture.

### Key results

- Expected squared error splits into bias², variance and noise. In the simulation, polynomials of degree 3 balanced them best (test MSE 0.117 against a noise floor of 0.090), and above degree 6 the variance exploded.
- Shrinking an unbiased estimator can lower its error: c·x̄ with c = 1/2 halved the mean squared error of x̄ in the worked example.
- A finite class needs about (ln |H| + ln(1/δ))/ε examples when a perfect hypothesis exists and (ln |H| + ln(2/δ))/(2ε²) when none need exist: 153 and 1,661 for 101 thresholds at ε = δ = 0.05.
- The VC dimension is the size of the largest shattered set. By the Sauer–Shelah lemma it turns the growth function from 2^m into a polynomial of degree d, and a class can be learned exactly when d is finite.
- The Rademacher complexity measures how well a class can match random signs on the sample. It shrinks like 1/√m for every class in this chapter, and for linear functions of bounded norm the bound 1/√m was nearly exact.
- Upper and lower bounds have the same rate, √(d/m) up to a logarithm, but constants far apart: at d = 10 and m = 10,000 the VC bound guarantees 0.138, and no learner can guarantee better than 0.0018.
- No learner works for every problem: generalization requires a restricted class or a preference among hypotheses.
- Validation pays for the number of models compared, not for their complexity, which is why it works where VC bounds are vacuous.
- Ridge has a primal and a dual form with the same answer; solve the smaller system. At 500 examples and 4,000 features the dual was about 50 times faster.
- Minimum-norm least squares on random features showed double descent: a peak of 32 at p = n = 100, then a second descent to 0.25, a third of the best classical error, as the coefficient norm fell from 141.5 to 7.4.

### Formula sheet

```math
\begin{aligned}
&\text{Risk:} && R(h) = \mathbb{E}\,\ell(h(x), y), \qquad \widehat R_S(h) = \tfrac{1}{m}\textstyle\sum_i \ell(h(x_i), y_i) \\
&\text{Bias–variance:} && \mathbb{E}\big[(y - \hat h_S(x))^2\big] = \big(f(x) - \mathbb{E}_S \hat h_S(x)\big)^2 + \mathrm{Var}_S\,\hat h_S(x) + \sigma^2 \\
&\text{Finite class:} && m \ge \frac{\ln|H| + \ln(1/\delta)}{\varepsilon} \ \text{(realizable)}, \qquad R - \widehat R \le \sqrt{\frac{\ln|H| + \ln(2/\delta)}{2m}} \ \text{(agnostic)} \\
&\text{Sauer–Shelah:} && \Pi_H(m) \le \textstyle\sum_{i=0}^{d}\binom{m}{i} \le \big(\tfrac{em}{d}\big)^d \\
&\text{VC bound:} && R(h) \le \widehat R_S(h) + \sqrt{\frac{2d\ln(em/d)}{m}} + \sqrt{\frac{\ln(1/\delta)}{2m}} \\
&\text{Rademacher:} && \widehat{\mathfrak R}_S(G) = \mathbb{E}_\sigma \sup_{g\in G}\tfrac{1}{m}\textstyle\sum_i \sigma_i g(z_i), \qquad R \le \widehat R + 2\mathfrak R_m(G) + \sqrt{\frac{\ln(1/\delta)}{2m}} \\
&\text{Massart:} && \widehat{\mathfrak R}_S \le \sqrt{2\ln N/m} \ \text{for } N \text{ labelings with values } \pm 1 \\
&\text{Lower bound:} && \Pr\Big[R(A(S)) - \inf_H R \gt \sqrt{\tfrac{d}{320m}}\Big] \ge \tfrac{1}{64} \ \text{for some } D \\
&\text{Stability:} && R \le \widehat R + 2\beta + (4m\beta + M)\sqrt{\frac{\ln(1/\delta)}{2m}} \\
&\text{Primal = dual:} && (X^\top X + \lambda I)^{-1}X^\top y = X^\top(XX^\top + \lambda I)^{-1}y
\end{aligned}
```

### Glossary

| Term | Meaning |
| --- | --- |
| Risk | Expected loss on new data |
| Empirical risk | Average loss on the training set |
| Generalization gap | Risk minus empirical risk |
| Bias | Distance between the average fit over training sets and the truth |
| Variance | Spread of the fits around their average |
| Approximation error | How far the best model in the class is from the best possible model |
| Estimation error | How far the chosen model is from the best in the class |
| PAC learnable | Learnable to accuracy ε with confidence 1 − δ from a number of examples that does not depend on the distribution |
| Shatter | Produce every labeling of a set of points |
| Growth function | The largest number of labelings a class produces on m points |
| VC dimension | The size of the largest shattered set |
| Rademacher complexity | The expected best match between the class and random signs on the sample |
| Uniform stability | The most that replacing one training example can change the loss anywhere |
| Interpolation threshold | The model size at which the training data can first be fitted exactly |
| Double descent | Test error that falls, peaks at the interpolation threshold, and falls again |
| Implicit regularization | The preference of a training algorithm for some solutions over others that fit equally well |

### Cheat sheet

| Question | Default answer |
| --- | --- |
| Underfitting or overfitting? | Look at training and validation error together, and at their learning curves |
| More data or more capacity? | Large gap that narrows with data: more data. Both errors high: more capacity |
| How much capacity? | Sweep the main setting by cross-validation; prefer the simplest model within one standard error of the best |
| Can the bound size my dataset? | No; use learning curves. Bounds give the shape: the gap shrinks like √(capacity/m) |
| Many features, few examples? | Regularize; solve the dual or use a kernel; avoid unregularized fits near p = n |
| Is a perfect training score bad? | Not by itself; check a held-out set and a random-label test |
| How many configurations can I try? | As many as the validation set supports: the optimism grows like √(ln K/m\_val); keep a final test set |

## Exercises

Eighteen exercises, two to four per level. Do the ones at your level and one level above; answer sketches for selected exercises follow the list. The numbers in the sketches come from `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. Model A has a training error of 2% and a validation error of 25%; model B has 18% and 19%. Diagnose each, and name one change that would help each.
2. Give an example from this chapter of a class with one parameter and unlimited capacity, and of a model with far more parameters than examples that still generalizes. What does that say about counting parameters?
3. You double the training set. Which part of the expected test error, bias², variance or noise, do you expect to shrink, and which not?

**L2: computing**

4. Nine measurements come from a distribution with mean μ = 2 and variance σ² = 9. For the estimator c·x̄, find the bias², variance and mean squared error at c = 1, the best c, and its mean squared error.
5. Find the VC dimension of unions of at most two intervals on a line. Which labeling of five points can they not produce?
6. Compute the empirical Rademacher complexity of intervals (value +1 inside, −1 outside) on three points by listing the eight sign vectors, and compare it with the 2/3 of thresholds in the worked example.

**L3: deriving**

7. For the shrunk mean c·x̄ of n draws, show that the mean squared error is smallest at c\* = μ²/(μ² + σ²/n) and that it then equals c\*·σ²/n.
8. How many examples guarantee, with probability 0.99, that every one of 1,000 classifiers has a training error within 0.02 of its true error?
9. Check Sauer’s bound and its (em/d)^d form at d = 3 and m = 8 against the exact count of labelings by lines in the plane from `capacity.py`.
10. Show that for linear functions with ‖w‖ ≤ B on points with ‖x‖ ≤ r, the empirical Rademacher complexity is at most Br/√m. Compare with the linear column of `capacity.py`.

**L4: proving**

11. Prove that intervals produce at most m(m + 1)/2 + 1 labelings of m points. Use Massart’s lemma to bound their Rademacher complexity at m = 1,000, and compare with the estimate in `capacity.py`.
12. With VC dimension 50, for which training-set sizes does the agnostic lower bound rule out guaranteeing an excess risk below 0.01? How many examples does the VC bound need to promise a gap of 0.01 with δ = 0.05?
13. Prove the identity (XᵀX + λI)⁻¹Xᵀ = Xᵀ(XXᵀ + λI)⁻¹ and count the multiply–adds of the primal and dual ridge solves at n = 500, p = 4,000. Compare the ratio with the times in `timings.py`.

**L5: designing**

14. A team has a gradient-boosted model with training accuracy 0.99 and validation accuracy 0.86, 2,000 training and 500 validation examples, and a budget for either 2,000 more labelled examples or a 500-configuration hyperparameter sweep evaluated on the 500 validation examples. Which do you choose, and why?
15. A model retrains every week on fresh data from a slowly drifting population. What guarantees can you give its stakeholders, and what monitoring backs them?
16. With 50,000 examples, a 10-million-parameter network reaches zero training error and slightly beats a regularized logistic regression on validation data. What evidence, beyond validation accuracy, would you collect before choosing?

**L6: researching**

17. Reproduce double descent with Legendre polynomial features of degree up to 200 on 30 noisy points of a sine curve, fitted by minimum-norm least squares. Where is the peak? Does the second descent go below the first minimum? What does a small ridge penalty do? Relate the results to Belkin and colleagues (2019).
18. Train `MLPClassifier` on the digits with 0%, 20%, 50% and 100% of the training labels shuffled. Plot training and test accuracy and the norm of the weights against the noise level, and relate the results to Zhang and colleagues (2017) and to the norm-based view of the frontier layer.

### Answer sketches

**1.** A: high variance, a large gap; get more data, regularize or simplify. B: high bias, both errors high and close; add features or capacity, or weaken the penalty. More data will help A, not B.

**3.** Variance, which falls roughly like 1/m for a fixed model. Bias depends on the class, not on the amount of data, and the noise belongs to the problem. That is why more data is the cure for variance only.

**4.** Var(x̄) = 9/9 = 1. At c = 1: bias² 0, variance 1, MSE 1. The best c is 4/(4 + 1) = 0.8, with bias² (0.2 · 2)² = 0.16, variance 0.64 and MSE 0.80, a 20% saving.

**5.** VC dimension 4. Four points are shattered (`exercises_check.py` finds all 16 labelings); on five points x₁ < … < x₅ the labeling 10101 needs three separate positive runs, which two intervals cannot make, so 31 of 32.

**6.** Intervals produce 7 of the 8 labelings of three points, all but (+, −, +). Seven sign vectors are copied exactly and score 1; for σ = (+, −, +) the best interval scores 1/3. The complexity is (7 + 1/3)/8 = 11/12 ≈ 0.917, above the 2/3 of thresholds because intervals have one more degree of freedom.

**8.** m ≥ (ln 1000 + ln(2/0.01))/(2 · 0.02²) = (6.908 + 5.298)/0.0008, so 15,258 examples.

**9.** Σ\_{i≤3} C(8, i) = 93 and (8e/3)³ = 380.9, against the 58 labelings lines actually produce. Both bounds are valid; the binomial sum is four times tighter than its closed form here, and Cover’s exact count is smaller still.

**11.** A labeling of sorted points by an interval is fixed by the first and last point inside it: C(m, 2) + m = m(m + 1)/2 choices, plus the empty labeling. At m = 1,000 that is 500,501 labelings, and Massart gives √(2 ln 500,501/1,000) = 0.1620, about twice the estimate 0.0778.

**12.** √(d/(320m)) ≥ 0.01 when m ≤ 50/(320 · 0.0001) = 1,562. The VC bound promises a gap of 0.01 only from m = 14,494,140, about 9,000 times more: the theory pins down the rate, not the constants.

**13.** Multiply Xᵀ(XXᵀ + λI) = (XᵀX + λI)Xᵀ on the left by (XᵀX + λI)⁻¹ and on the right by (XXᵀ + λI)⁻¹. The primal costs about np² + p³/3 = 2.93e10 multiply–adds and the dual n²p + n³/3 + np = 1.04e9, a ratio of 28; the measured ratio is about 50. The rest is most likely memory traffic: a 4,000 × 4,000 matrix of doubles takes 128 MB, far more than the processor’s cache, while a 500 × 500 one takes 2 MB.

**14.** The data. The validation estimate of each configuration is uncertain, and the union bound over 500 of them on 500 examples guarantees only a gap of ±0.0995, larger than any gain a sweep is likely to find, so the winner will be flattered. A gap of 0.13 between training and validation accuracy is the signature of variance, which more data reduces. If a sweep is run anyway, keep a separate test set for the final number.

## Interview questions

Typical questions at each level, with the core of a strong answer. Interviewers usually care less about constants than about whether you can turn the theory into a decision.

### L2: junior

**What is the bias–variance trade-off?** Expected squared error is bias² plus variance plus irreducible noise. A simple model is consistently wrong (bias); a flexible model is right on average but changes a lot with the training sample (variance). Making a model more flexible usually lowers bias and raises variance, so test error is lowest somewhere in between.

**What is overfitting, and how do you detect it?** Fitting the noise in the training data as if it were pattern. The sign is a training error much lower than the validation error, growing as the model becomes more flexible; learning curves and validation curves show it.

**Why does more data help?** It lowers variance: chance patterns that a flexible model can latch onto become rarer as the sample grows, so the gap between training and test error shrinks. It does nothing for bias.

### L3: mid-level

**Training accuracy 99%, validation 80%. What do you do?** It is a variance problem, assuming the split is clean. First check for leakage and for a split that mixes groups or time. Then regularize, simplify, average models or get more data, and plot learning curves to see whether more data would close the gap. Tune on cross-validation, not on the test set.

**What is the VC dimension of a linear classifier in R^d, and what does it tell you?** d + 1, since a hyperplane with a bias shatters d + 1 points in general position and no d + 2. It gives the worst-case rate at which training error approaches test error, about √(d/m), so roughly the number of examples needed per parameter for a linear model. It is a worst case and ignores margins and norms.

**How does regularization reduce overfitting, in this chapter’s terms?** It shrinks the effective class: a norm penalty limits the Rademacher complexity (for linear functions, to about Br/√m), and it makes the algorithm uniformly stable. Both bound the gap; the price is some bias, which is why the strength is tuned.

**Why can you not tune and report on the same folds?** Choosing the best of many configurations on the same data selects for lucky noise; the reported score is the maximum of noisy estimates and is optimistic (the winner’s curse). Use nested cross-validation or a separate test set.

### L4: senior

**State a generalization bound and explain each term.** With probability 1 − δ, for all h in H: R(h) ≤ R̂(h) + 2ℜ\_m(G) + √(ln(1/δ)/(2m)). The first term is what you see, the second is the class’s capacity to fit noise on samples of size m, and the third is the price of confidence, from McDiarmid’s inequality. The proof is symmetrization with a ghost sample plus concentration.

**Why use Rademacher complexity rather than the VC dimension?** It depends on the data distribution and on the actual sample, it applies to real-valued losses, and it handles norm-constrained classes such as kernels and margins, where the VC dimension is infinite or far too pessimistic. The VC bound follows from it through Massart’s lemma and Sauer–Shelah.

**Why do classical bounds not explain deep learning, and what might?** Networks have more parameters than examples and can fit random labels, so any bound that depends only on the class is vacuous. Explanations must depend on the algorithm and the data: implicit regularization toward small-norm solutions, stability of the training procedure, and PAC-Bayes bounds around flat minima, which have given nonvacuous numbers.

**Explain double descent.** Test error follows the U while the model cannot interpolate, peaks when the parameter count reaches the number of examples, where the fit is nearly singular and its norm explodes, and falls again beyond, because among the many interpolating solutions the algorithm picks one of small norm, and the norm shrinks as the model grows. A little regularization removes the peak.

### L5: staff and architect

**Should we invest in more labelled data or a bigger model?** Measure learning curves for the model you would ship at several data sizes and capacities, fit power laws, and extrapolate both. If validation error is still falling with data and the gap is large, buy data; if both errors are high and flat in data, buy capacity. Compare cost per point of improvement, and keep a test set untouched by the decision.

**How do you stop many teams from overfitting a shared validation set?** Treat validation as a budget: limit and log the number of evaluations, refresh or rotate the validation data, keep a hidden test set evaluated rarely, and report confidence intervals and the number of configurations tried. Reusable-holdout methods add noise to answers to slow the leak.

**A model trained in one region is deployed to another. What does the theory say, and what do you do?** The guarantees assume one distribution, so they say nothing about the new region. Measure performance there on labelled samples, monitor input drift, recalibrate, and retrain or fine-tune with local data before trusting the old metrics.

## Further reading

One recommendation per need, ordered by level. The papers behind the theory and frontier layers are named where they are used.

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James, Witten, Hastie, Tibshirani and Taylor, [*An Introduction to Statistical Learning, with Applications in Python*](https://statlearning.com), sections 2.2.2 and 10.8 | The bias–variance trade-off, and interpolation and double descent, gently and with pictures; free PDF from the authors |
| L2–L3 | scikit-learn user guide, [Validation curves: plotting scores to evaluate models](https://scikit-learn.org/stable/modules/learning_curve.html) | Learning and validation curves in the library, with the display helpers that plot them |
| L3 | Hastie, Tibshirani and Friedman, [*The Elements of Statistical Learning*](https://web.stanford.edu/~hastie/ElemStatLearn/), 2nd edition, chapter 7 | Model assessment and selection: bias, variance, optimism, effective parameters, cross-validation and the bootstrap; free PDF |
| L3–L4 | Shalev-Shwartz and Ben-David, [*Understanding Machine Learning: From Theory to Algorithms*](http://www.cs.huji.ac.il/~shais/UnderstandingMachineLearning) (Cambridge University Press, 2014), chapters 2–6 and 13 | PAC learning, the no-free-lunch theorem, the VC dimension and the fundamental theorem, and stability, with full proofs; free PDF |
| L4 | Mohri, Rostamizadeh and Talwalkar, [*Foundations of Machine Learning*](https://cs.nyu.edu/mohri/mlbook/), 2nd edition (MIT Press, 2018), chapters 2–4 | Rademacher complexity, growth functions and lower bounds with the constants used in this chapter; open access |
| L4–L5 | Bartlett and Mendelson (2002), “Rademacher and Gaussian complexities: risk bounds and structural results”, and Bousquet and Elisseeff (2002), “Stability and generalization” | The two papers behind data-dependent and algorithm-dependent bounds |
| L6 | The papers named in the Frontier layer | Random labels, double descent, benign overfitting, ridgeless regression, PAC-Bayes bounds, generalization measures and scaling laws |

**Companion code.** Every listing in this chapter, plus the scripts behind its charts, timings and exercise answers, is in the chapter’s [code bundle](code/): a `python/` folder and two Rust crates (`slt-rs`, dependency-free, and `slt-ext` for the nalgebra comparison).

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) · [12.6 k-NN and naive Bayes →](../06-k-nn-and-naive-bayes/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
