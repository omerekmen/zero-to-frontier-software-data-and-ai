# 12.7 SVMs and kernel methods

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) · [12.8 Decision trees →](../08-decision-trees/README.md) · [Code](code/)

A support vector machine draws the boundary that stays as far as possible from both classes, and the kernel trick lets the same linear algorithm draw curved boundaries without ever building the curved features. This chapter goes from the geometry of the margin to reproducing kernel Hilbert spaces, the theory that also explains kernel ridge regression, Gaussian processes and, at the frontier, the neural tangent kernel.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain what a margin and support vectors are, what C and the kernel trick do, and when an SVM is a good first choice |
| L2 | Formal setup, worked example, Python | Write the hard- and soft-margin problems, the hinge loss and the dual, solve a small margin by hand, and implement SMO and dual coordinate descent so that they match scikit-learn |
| L3 | Derivations, in practice, Rust | Derive the dual, the KKT conditions, the SMO step and kernel ridge regression; tune C and γ inside cross-validation, turn scores into probabilities, and build an SMO solver with a kernel cache in Rust |
| L4 | Theory and proofs, at scale | State the representer theorem and the theorems of Mercer and Moore–Aronszajn, the leave-one-out and margin bounds and universal consistency; estimate training cost and use Nyström and random features |
| L5 | Architecture and trade-offs | Choose between linear SVMs, kernel SVMs, kernel approximations, trees and neural networks for a product, and serve a kernel model |
| L6 | Frontier | Explain the neural tangent kernel, kernel machines at scale, attention as a kernel smoother, and kernel machines that learn their own features |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) | Prediction by similarity; why features must be scaled | L1 |
| [12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) | Linear classifiers; the logistic loss beside the hinge loss | L2 |
| [12.2 Regularization](../02-regularization/README.md) | The ridge penalty; C as an inverse regularization strength | L2 |
| [1.2 Vectors and matrices](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) | Dot products, norms, Gram matrices | L2 |
| [1.9 Optimization](../../part-01-mathematical-foundations/09-optimization.md) | Lagrange multipliers, KKT conditions, duality | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Cross-validation, calibration | L3 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | Positive semidefinite matrices, eigenvalues | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) | Rademacher complexity, margins, consistency | L4 |

## [L1] The big idea

Picture two groups of points on a sheet of paper, say loan applications that were repaid and ones that were not, placed by two measurements. If a straight line can separate them, usually many lines can. A support vector machine (SVM) picks the line with the widest empty band around it, a street with one group on each side. A line that passes close to some points will misclassify new points that land slightly beyond them; the widest street leaves the most room for that error.

**Support vectors.** The width of the street is decided by the few points that touch its edges. Move any other point, as long as it does not cross onto the street, and the line stays where it is; delete it and nothing changes. The touching points are the support vectors, and a trained SVM is nothing more than a list of them with a weight each. In the worked example below 3 of 8 points are support vectors; on the breast-cancer data of the Python section, 96 of 398.

**A soft margin and C.** Real classes overlap, so the SVM is allowed to leave points on the street or on the wrong side, at a price. The constant C sets the price. A large C makes violations expensive: the street narrows until few points violate it, and the model may follow noise. A small C makes them cheap: the street widens, more points sit on it, and all of those become support vectors. In the worked example, C = 0.1 gives a street 3.13 wide resting on 6 points, and C = 10 a street 0.71 wide resting on 3.

**The kernel trick.** When no straight line separates the classes, add coordinates until one does. The points −2, −1, 1, 2 on a line, labelled +, −, −, +, cannot be split by one threshold, but after the map x → (x, x²) the line x² = 2.5 splits them. The SVM never needs the new coordinates themselves, only dot products between pairs of points. So the dot product can be replaced by a kernel k(x, z), a similarity function that equals a dot product in some feature space, without computing that space at all. The most used one, the Gaussian or RBF kernel exp(−γ‖x − z‖²), corresponds to infinitely many features. With it, a prediction is a weighted vote of the new point’s similarities to the support vectors: k-NN (12.6) with a learned set of neighbours and learned weights.

**γ and scaling.** γ sets how far a support vector’s influence reaches. A large γ makes each one matter only right next to itself, so the boundary can wrap around single points and overfit; a small γ makes the boundary almost straight. Because the kernel is built on distances, features must be on comparable scales, as for k-NN: on the wine data an RBF SVM scores 0.657 in cross-validation on the raw features and 0.983 after standardizing them.

**Where SVMs are used today.** Linear SVMs remain a strong, cheap baseline for text and other data with many sparse features: on the movie reviews of 12.6 a linear SVM reaches 0.855 accuracy against 0.817 for naive Bayes. Kernel SVMs suit small and medium tables, up to tens of thousands of examples, where they are accurate and need little tuning beyond C and γ. Past that their training time grows roughly with the square of the number of examples, and gradient-boosted trees (12.9) or neural networks take over. The mathematics outlived the method: kernels reappear in Gaussian processes (12.12), kernel PCA (12.11) and the theory of very wide neural networks (13.11).

## [L2] Formal setup

**Data and classifier.** Training points (xᵢ, yᵢ), i = 1, …, n, with xᵢ ∈ ℝᵖ and labels yᵢ ∈ {−1, +1}. A linear classifier f(x) = w·x + b predicts sign f(x).

**Margins.** The *functional margin* of a point is yᵢ f(xᵢ): positive when the point is classified correctly, large when it is far on the right side. Its *geometric margin* yᵢ f(xᵢ)/‖w‖ is its signed distance to the boundary. Multiplying w and b by the same positive number leaves the boundary where it is, so the scale is fixed by asking that the closest points have functional margin exactly 1. The street then runs from f = −1 to f = +1, and its width is 2/‖w‖: widening the street is shrinking ‖w‖.

**Hard margin.** For separable data:

```math
\min_{w,\,b}\ \tfrac12\|w\|^2 \quad\text{subject to}\quad y_i\,(w\cdot x_i + b) \ge 1,\qquad i = 1,\dots,n
```

**Soft margin.** Slack variables ξᵢ ≥ 0 let a point sit inside the street (0 < ξᵢ ≤ 1) or on the wrong side (ξᵢ > 1), and C prices them:

```math
\min_{w,\,b,\,\xi}\ \tfrac12\|w\|^2 + C\sum_{i=1}^n \xi_i \quad\text{subject to}\quad y_i\,(w\cdot x_i + b) \ge 1 - \xi_i,\quad \xi_i \ge 0
```

At the optimum each ξᵢ is as small as its constraint allows, ξᵢ = max(0, 1 − yᵢ f(xᵢ)), so the same problem is an unconstrained one with the *hinge loss*:

```math
\min_{w,\,b}\ \tfrac12\|w\|^2 + C\sum_{i=1}^n \max\bigl(0,\ 1 - y_i f(x_i)\bigr)
```

Dividing by nC shows it is regularized risk minimization, the mean hinge loss plus (λ/2)‖w‖² with λ = 1/(nC): the ridge penalty of 12.2 on a different loss. C large means little regularization.

**Losses compared.** The chart plots the loss of one point against its margin z = y f(x). The hinge loss upper-bounds the 0-1 loss, is convex, and is exactly 0 for every point with margin of at least 1. That last property is what makes most training points drop out of an SVM. The logistic loss of 12.3 is positive everywhere, so logistic regression gives every point some weight; the squared hinge, which LinearSVC uses by default, is smooth at 1 but still exactly 0 beyond it.

![The hinge loss is exactly zero beyond margin 1; the logistic loss never is. losses.csv from linear_svm.py · margins from −2 to 3 in steps of 0.05](images/1-the-hinge-loss-is-exactly-zero.png)

*losses.csv from linear\_svm.py · margins from −2 to 3 in steps of 0.05*

**The dual.** With one Lagrange multiplier αᵢ per constraint (derived in the derivations layer), the soft-margin problem becomes

```math
\max_{\alpha}\ \sum_{i=1}^n \alpha_i - \tfrac12\sum_{i,j}\alpha_i\alpha_j\,y_i y_j\,x_i\cdot x_j \quad\text{subject to}\quad 0 \le \alpha_i \le C,\quad \sum_{i=1}^n \alpha_i y_i = 0,
\qquad w = \sum_{i=1}^n \alpha_i y_i x_i
```

The solution sorts the training points into three kinds:

| αᵢ | Margin yᵢ f(xᵢ) | The point | Name |
| --- | --- | --- | --- |
| 0 | ≥ 1 | Outside the street, correct side | Not a support vector |
| 0 < αᵢ < C | = 1 | On the edge of the street | Free (margin) support vector |
| C | ≤ 1 | On the street or the wrong side | Bound support vector |

Solvers, including libsvm and the code in this chapter, minimize the negative, ½αᵀQα − Σαᵢ with Qᵢⱼ = yᵢyⱼ xᵢ·xⱼ; the dual objective values printed later are of that minimized form, so they are negative.

**Kernels.** The data enter the dual only through dot products xᵢ·xⱼ, and the prediction only through xᵢ·x. Replacing both by a kernel k gives

```math
f(x) = \sum_{i=1}^n \alpha_i y_i\, k(x_i, x) + b, \qquad Q_{ij} = y_i y_j\, k(x_i, x_j)
```

A symmetric function k is a *positive semidefinite kernel* if every Gram matrix Kᵢⱼ = k(xᵢ, xⱼ) it builds is positive semidefinite. Exactly then k(x, z) = ⟨φ(x), φ(z)⟩ for some feature map φ into a Hilbert space (the theory layer proves it), so the dual stays a convex problem and the SVM is a linear classifier in that space.

| Kernel | k(x, z) | scikit-learn | Features it stands for |
| --- | --- | --- | --- |
| Linear | x·z | `kernel="linear"` | the p inputs |
| Polynomial | (γ x·z + r)ᵈ | `kernel="poly"`, `gamma`, `coef0`, `degree` | all monomials of degree ≤ d, C(p + d, d) of them |
| Gaussian (RBF) | exp(−γ‖x − z‖²) | `kernel="rbf"` (the default), `gamma` | infinitely many |
| Sigmoid | tanh(γ x·z + r) | `kernel="sigmoid"` | none in general: not positive semidefinite |

scikit-learn’s default `gamma="scale"` is 1/(p·Var(X)), with Var(X) the variance of all entries of the training matrix; for standardized features that is 1/p.

**Kernel ridge regression and SVR.** The same substitution works for any method that uses data only through dot products. Ridge regression with a kernel minimizes Σ(yᵢ − f(xᵢ))² + λ‖f‖² and has the closed form α = (K + λI)⁻¹y, f(x) = Σαᵢ k(xᵢ, x) (`KernelRidge`). Support vector regression (`SVR`) uses the ε-insensitive loss max(0, |y − f(x)| − ε), which, like the hinge, is zero for most points and so gives a sparse α.

**Library naming.**

| Concept | scikit-learn | linfa-svm | This chapter’s code |
| --- | --- | --- | --- |
| Cost of violations | `C` | `pos_neg_weights(c_pos, c_neg)` | `C`, `c` |
| RBF width | `gamma`: exp(−γ‖x − z‖²) | `gaussian_kernel(eps)`: exp(−‖x − z‖²/eps), so eps = 1/γ | `gamma` |
| αᵢyᵢ | `dual_coef_`, support vectors only | `alpha`, signed, every point | `alpha` times `y` |
| b | `intercept_` | `-rho` | `b` |
| Support vectors | `support_`, `support_vectors_`, `n_support_` | `nsupport()` | points with αᵢ > 0 |
| Stopping tolerance | `tol` (1e-3 for `SVC`, 1e-4 for `LinearSVC`) | `eps` (default 1e-7) | `tol` |
| Linear solver | `LinearSVC` (liblinear; penalizes the intercept) | none | `dcd` |
| Probabilities | `CalibratedClassifierCV(SVC(), ensemble=False)`; `SVC(probability=True)` is deprecated since 1.9 and goes in 1.11 | Platt scaling | none |

## [L2] Worked example

Eight points in the plane, small enough to solve by hand. `worked_example.py` in the [code bundle](code/) checks every number below with exact fractions and with scikit-learn.

**Step 1: the widest line.** Four positives and four negatives:

| Point | Label | y(w·x + b) with w = (1, 0), b = −2 |
| --- | --- | --- |
| (3, 1) | + | 1 |
| (3, −1) | + | 1 |
| (6, 1) | + | 4 |
| (6, −1) | + | 4 |
| (1, 0) | − | 1 |
| (0, 1) | − | 2 |
| (0, −1) | − | 2 |
| (−1, 0) | − | 3 |

Every positive has x₁ ≥ 3 and every negative x₁ ≤ 1, and the closest pairs, (1, 0) against (3, ±1), are 2 apart along x₁. No street can be wider than that gap, and the vertical street from x₁ = 1 to x₁ = 3 reaches it. Its centre line is x₁ = 2, which with the closest points at functional margin 1 means w = (1, 0) and b = −2. The width 2/‖w‖ = 2, and the three points with margin exactly 1 are the support vectors.

**Step 2: the dual by hand.** Only the support vectors get α > 0, so there are three unknowns: α₁ for (1, 0) and, by symmetry, the same a for (3, 1) and (3, −1). The condition Σαᵢyᵢ = 0 gives 2a − α₁ = 0. The first coordinate of w = Σαᵢyᵢxᵢ gives 3a + 3a − α₁ = 1. So a = 1/4 and α₁ = 1/2, and the second coordinate, a − a = 0, checks itself. The dual objective Σαᵢ − ½‖w‖² = 1 − 1/2 = 1/2 equals the primal objective ½‖w‖² = 1/2: there is no duality gap. scikit-learn’s `SVC(kernel="linear", C=1e6)` returns the same three support vectors with α = 0.5, 0.25, 0.25, w = (1, 0) and b = −2.

**Step 3: a soft margin.** Add a ninth point, a positive at (1.5, 0.5), inside the old street. The data are still separable, by the line 2x₁ + 2x₂ = 3, but only with a much narrower street. The trade-off is now visible in C:

| C | w₁ | w₂ | b | Width 2/‖w‖ | Support vectors | Sum of hinge losses |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | [0.638](../../part-00-orientation/01-how-to-use-this-series.md) | 0.042 | −0.958 | 3.126 | 6 | 1.829 |
| 1 | 0.846 | 0.269 | −1.269 | 2.252 | 4 | 1.442 |
| 10 | 2.000 | 2.000 | −3.000 | 0.707 | 3 | 0.000 |
| 100 | 2.000 | 2.000 | −3.000 | 0.707 | 3 | 0.000 |

With C = 0.1 the SVM nearly ignores the newcomer: the street stays almost vertical and wider than before, and it pays a total hinge loss of 1.83 for the points it leaves inside. From C = 10 on, violations cost more than narrowing does, and the answer is the hard-margin line, tilted by 45°, 0.71 wide. One point moved the boundary that much because every point near the street has a say in where it runs.

**Step 4: a kernel.** Four points on a line, x = −2, −1, 1, 2, labelled +, −, −, +. No single threshold separates them. With the feature map φ(x) = (x, x²) the positives sit at height x² = 4 and the negatives at height 1, and the kernel is k(x, z) = φ(x)·φ(z) = xz + x²z². Its Gram matrix, all the SVM ever needs:

|  | −2 | −1 | 1 | 2 |
| --- | --- | --- | --- | --- |
| −2 | 20 | 6 | 2 | 12 |
| −1 | 6 | 2 | 0 | 2 |
| 1 | 2 | 0 | 2 | 6 |
| 2 | 12 | 2 | 6 | 20 |

In the feature plane the widest street is horizontal, halfway between heights 1 and 4. So w = (0, w₂), and the margin conditions 4w₂ + b = 1 and w₂ + b = −1 give w₂ = 2/3 and b = −5/3. All four points touch the street; αᵢ = 1/9 for each reproduces w = Σαᵢyᵢφ(xᵢ) = (0, 2/3). Predictions need only the kernel: f(x) = Σαᵢyᵢk(xᵢ, x) + b gives f(0) = −5/3, f(1.5) = −1/6 and f(3) = 13/3, and the boundary x² = 5/2 is the pair of thresholds x = ±1.58 on the original line.

scikit-learn, given the same Gram matrix as a precomputed kernel, returns α = 1/18, 0, 2/9 and 1/6 for the four points, and the same b = −5/3. Both α are correct. With four points on the margin there are four unknowns but only three equations, so the dual solution is not unique; w and b are, because ½‖w‖² is strictly convex.

**Step 5: the RBF kernel as a similarity.** With γ = 0.5, k = exp(−0.5·d²) is 1 at distance 0, 0.6065 at distance 1, 0.1353 at distance 2 and 0.0111 at distance 3. A support vector’s vote fades within a few multiples of 1/√γ ≈ 1.41, which is why γ has to be chosen together with the scale of the features.

## [L2] Python

Three scripts build the methods of the formal setup from scratch and check them against scikit-learn.

| Script | What it shows |
| --- | --- |
| `svm_smo.py` | The kernel SVM dual solved by SMO with libsvm’s second-order working-set selection, against `SVC` |
| `linear_svm.py` | The linear SVM solved by dual coordinate descent, against `LinearSVC`; the hinge loss beside the logistic loss |
| `kernels.py` | A kernel against its explicit feature map, which similarity functions are kernels, kernel ridge regression |

**The data.** The breast-cancer data, also used in 12.6: 569 tumours, 30 measurements, split 70/30 with the classes stratified, and standardized with the training part’s means and standard deviations. Labels are coded −1 and +1. The two-moons data are 600 points from `make_moons` with noise 0.25, half of them held out for testing.

### A kernel SVM from scratch: `svm_smo.py`

SMO (sequential minimal optimization; Platt, 1998) changes two dual variables at a time, because the constraint Σαᵢyᵢ = 0 forbids moving only one. Each step picks the pair that most violates the optimality conditions, the second one by the largest decrease of a quadratic model (Fan, Chen and Lin, 2005), solves the two-variable problem in closed form, clips it into the box \[0, C\], and updates the gradient with two rows of Q. The loop stops when the largest violation is below `tol`. This is the algorithm inside libsvm, and so inside `SVC`, without libsvm’s shrinking and kernel cache.

```python
"""A kernel SVM from scratch: the dual problem solved by SMO with the second-order working
set selection of libsvm (Fan, Chen and Lin, 2005), checked against scikit-learn's SVC."""

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer, make_moons
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

Array = NDArray[np.float64]
TAU = 1e-12  # stands in for a zero or negative curvature, as in libsvm


def rbf(a: Array, b: Array, gamma: float) -> Array:
    sq = (a**2).sum(1)[:, None] + (b**2).sum(1)[None, :] - 2 * a @ b.T
    return np.exp(-gamma * np.maximum(sq, 0.0))


def linear(a: Array, b: Array, gamma: float) -> Array:
    return a @ b.T


class SMO:
    """C-SVC dual: minimize 1/2 a'Qa - sum(a) subject to 0 <= a <= C and y'a = 0,
    where Q_ij = y_i y_j K(x_i, x_j)."""

    def __init__(self, C: float, tol: float = 1e-3, max_iter: int = 10_000_000) -> None:
        self.C, self.tol, self.max_iter = C, tol, max_iter

    def fit(self, K: Array, y: Array) -> "SMO":
        C, n = self.C, len(y)
        Q = y[:, None] * y[None, :] * K
        QD = np.diag(Q).copy()
        a = np.zeros(n)
        G = -np.ones(n)  # gradient Qa - e at a = 0
        it = 0
        while it < self.max_iter:
            up = ((y > 0) & (a < C)) | ((y < 0) & (a > 0))  # can move to raise y_t a_t
            low = ((y > 0) & (a > 0)) | ((y < 0) & (a < C))
            score = np.where(up, -y * G, -np.inf)
            i = int(np.argmax(score))
            g_max = score[i]
            g_max2 = np.max(np.where(low, y * G, -np.inf))
            if g_max + g_max2 < self.tol:  # the maximal violating pair is within tol
                break
            grad_diff = g_max + y * G
            quad = QD[i] + QD - 2 * y[i] * y * Q[i]
            quad = np.where(quad > 0, quad, TAU)
            gain = np.where(low & (grad_diff > 0), -(grad_diff**2) / quad, np.inf)
            j = int(np.argmin(gain))
            ai, aj = a[i], a[j]
            if y[i] != y[j]:
                q = max(QD[i] + QD[j] + 2 * Q[i, j], TAU)
                delta = (-G[i] - G[j]) / q
                diff = ai - aj
                a[i] += delta
                a[j] += delta
                if diff > 0:
                    if a[j] < 0:
                        a[j], a[i] = 0.0, diff
                elif a[i] < 0:
                    a[i], a[j] = 0.0, -diff
                if diff > 0:
                    if a[i] > C:
                        a[i], a[j] = C, C - diff
                elif a[j] > C:
                    a[j], a[i] = C, C + diff
            else:
                q = max(QD[i] + QD[j] - 2 * Q[i, j], TAU)
                delta = (G[i] - G[j]) / q
                total = ai + aj
                a[i] -= delta
                a[j] += delta
                if total > C:
                    if a[i] > C:
                        a[i], a[j] = C, total - C
                elif a[j] < 0:
                    a[j], a[i] = 0.0, total
                if total > C:
                    if a[j] > C:
                        a[j], a[i] = C, total - C
                elif a[i] < 0:
                    a[i], a[j] = 0.0, total
            G += Q[i] * (a[i] - ai) + Q[j] * (a[j] - aj)
            it += 1
        self.alpha, self.iterations = a, it
        self.violation = g_max + g_max2
        self.objective = 0.5 * a @ (G - 1.0)  # 1/2 a'Qa - sum(a), since G = Qa - e
        # b from the free support vectors, where y_t f(x_t) = 1 holds exactly
        yG = y * G
        free = (a > 0) & (a < C)
        if free.any():
            rho = yG[free].mean()
        else:
            at_upper, at_lower = a >= C, a <= 0
            ub = np.min(yG[(at_upper & (y < 0)) | (at_lower & (y > 0))], initial=np.inf)
            lb = np.max(
                yG[(at_upper & (y > 0)) | (at_lower & (y < 0))], initial=-np.inf
            )
            rho = (ub + lb) / 2
        self.b = -rho
        self.y = y
        return self

    def decision(self, K_test: Array) -> Array:
        """K_test[t, i] = K(x_test_t, x_i) for the training points x_i."""
        return K_test @ (self.alpha * self.y) + self.b


def compare(
    name: str,
    x_tr: Array,
    y_tr: Array,
    x_te: Array,
    y_te: Array,
    kernel: str,
    C: float,
    gamma: float,
) -> None:
    kern = rbf if kernel == "rbf" else linear
    ours = SMO(C=C).fit(kern(x_tr, x_tr, gamma), y_tr)
    sk = SVC(C=C, kernel=kernel, gamma=gamma, tol=1e-3, shrinking=False).fit(x_tr, y_tr)
    a_sk = np.zeros(len(y_tr))
    a_sk[sk.support_] = np.abs(sk.dual_coef_[0])
    Q = y_tr[:, None] * y_tr[None, :] * kern(x_tr, x_tr, gamma)
    obj_sk = 0.5 * a_sk @ Q @ a_sk - a_sk.sum()
    f_ours = ours.decision(kern(x_te, x_tr, gamma))
    f_sk = sk.decision_function(x_te)
    sv = ours.alpha > 1e-8
    bound = ours.alpha >= C - 1e-8
    print(
        f"{name}: {len(y_tr)} training points, {kernel} kernel, C = {C}, gamma = {gamma:.4g}"
    )
    print("                       from scratch   scikit-learn")
    print(f"   iterations          {ours.iterations:12d}   {sk.n_iter_[0]:12d}")
    print(f"   dual objective      {ours.objective:12.6f}   {obj_sk:12.6f}")
    print(f"   support vectors     {sv.sum():12d}   {len(sk.support_):12d}")
    print(f"     of them at C      {bound.sum():12d}   {(a_sk >= C - 1e-8).sum():12d}")
    print(f"   b                   {ours.b:12.6f}   {sk.intercept_[0]:12.6f}")
    acc_o, acc_s = (np.sign(f_ours) == y_te).mean(), (sk.predict(x_te) == y_te).mean()
    print(f"   test accuracy       {acc_o:12.4f}   {acc_s:12.4f}")
    agree = (np.sign(f_ours) == np.sign(f_sk)).sum()
    print(
        f"   test predictions agree on {agree}/{len(y_te)}; max |f diff| {np.abs(f_ours - f_sk).max():.1e};"
        f" final KKT violation {ours.violation:.1e}"
    )


x, y = load_breast_cancer(return_X_y=True)
y = np.where(y == 1, 1.0, -1.0)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
sc = StandardScaler().fit(x_tr)
s_tr, s_te = sc.transform(x_tr), sc.transform(x_te)
gamma = 1.0 / (s_tr.shape[1] * s_tr.var())  # scikit-learn's gamma="scale"
print("1. Breast cancer, standardized\n")
compare("RBF", s_tr, y_tr, s_te, y_te, "rbf", 1.0, gamma)
print()
compare("Linear", s_tr, y_tr, s_te, y_te, "linear", 1.0, 0.0)

print("\n2. Two moons, noise 0.25\n")
xm, ym = make_moons(n_samples=600, noise=0.25, random_state=0)
ym = np.where(ym == 1, 1.0, -1.0)
m_tr, m_te, ym_tr, ym_te = train_test_split(xm, ym, test_size=0.5, random_state=0)
compare("RBF", m_tr, ym_tr, m_te, ym_te, "rbf", 10.0, 1.0)

print("\n3. Tolerance against work and accuracy (breast cancer, RBF, C = 1)")
print("       tol   iterations   dual objective   max |f - f(tol=1e-8)| on test")
K_tr, K_te = rbf(s_tr, s_tr, gamma), rbf(s_te, s_tr, gamma)
ref = SMO(C=1.0, tol=1e-8).fit(K_tr, y_tr)
f_ref = ref.decision(K_te)
for tol in (1e-1, 1e-2, 1e-3, 1e-5, 1e-8):
    m = SMO(C=1.0, tol=tol).fit(K_tr, y_tr)
    print(
        f"   {tol:7.0e}   {m.iterations:10d}   {m.objective:14.8f}   {np.abs(m.decision(K_te) - f_ref).max():.1e}"
    )
```

Output:

```text
1. Breast cancer, standardized

RBF: 398 training points, rbf kernel, C = 1.0, gamma = 0.03333
                       from scratch   scikit-learn
   iterations                   156            164
   dual objective        -42.768065     -42.768062
   support vectors               96             96
     of them at C                45             45
   b                      -0.267965      -0.267985
   test accuracy             0.9532         0.9532
   test predictions agree on 171/171; max |f diff| 6.6e-04; final KKT violation 9.8e-04

Linear: 398 training points, linear kernel, C = 1.0, gamma = 0
                       from scratch   scikit-learn
   iterations                   918            903
   dual objective        -14.197500     -14.197500
   support vectors               27             27
     of them at C                11             11
   b                       0.232339       0.232273
   test accuracy             0.9532         0.9532
   test predictions agree on 171/171; max |f diff| 6.6e-03; final KKT violation 9.4e-04

2. Two moons, noise 0.25

RBF: 300 training points, rbf kernel, C = 10.0, gamma = 1
                       from scratch   scikit-learn
   iterations                    65            112
   dual objective       -300.213872    -300.213872
   support vectors               38             38
     of them at C                32             32
   b                      -0.056281      -0.056374
   test accuracy             0.9233         0.9233
   test predictions agree on 300/300; max |f diff| 5.6e-04; final KKT violation 4.8e-04

3. Tolerance against work and accuracy (breast cancer, RBF, C = 1)
       tol   iterations   dual objective   max |f - f(tol=1e-8)| on test
     1e-01           68     -42.73268547   4.5e-02
     1e-02          112     -42.76778247   3.8e-03
     1e-03          156     -42.76806471   4.2e-04
     1e-05          245     -42.76806816   4.3e-06
     1e-08          381     -42.76806816   0.0e+00
```

**Reading it.**

- **The same optimum by slightly different paths.** On every problem the two dual objectives agree to six or more digits, the support vectors and the bound ones among them are the same, and every test prediction agrees. The decision values differ by up to 6.6 × 10⁻⁴ (6.6 × 10⁻³ for the linear kernel) because both solvers stop at the tolerance 10⁻³, not at the exact optimum. The iteration counts differ a little because libsvm breaks ties toward the last index and NumPy’s `argmax` toward the first, and because libsvm stores kernel values in single precision.
- **The model is the support vectors.** The RBF SVM keeps 96 of the 398 training points, 45 of them at the bound C, so inside or beyond the street; the linear SVM keeps only 27. On the two moons, with C = 10, 32 of the 38 support vectors sit at the bound: the classes overlap, and with a high price on violations the overlap is all that holds the boundary in place.
- **The linear kernel takes six times as many steps.** 918 against 156. The linear Gram matrix has rank at most 30, the number of features, so the 398-variable dual is flat in most directions and SMO makes many small moves along them; the RBF Gram matrix has full rank.
- **The tolerance buys accuracy cheaply.** Each tenfold tightening adds a few dozen iterations, and the decision values move by less than half the tolerance: 4.2 × 10⁻⁴ at the default 10⁻³. For predictions, the default is enough; a tighter tolerance matters only when the α themselves are the output.

### A linear SVM from scratch: `linear_svm.py`

For a linear kernel there is a cheaper way. Dual coordinate descent (Hsieh et al., 2008) keeps w = Σαᵢyᵢxᵢ up to date, so the derivative of the dual in one αᵢ costs one dot product, yᵢw·xᵢ − 1, and the one-variable problem has a closed-form solution clipped to \[0, C\]. The method needs no kernel matrix and visits the coordinates in a random order every pass. It is the default solver of liblinear and so of `LinearSVC`, which handles the intercept by appending a constant feature 1, so the intercept is penalized too.

```python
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
```

Output:

```text
1. Dual coordinate descent against LinearSVC (breast cancer, standardized, C = 1)
   loss            epochs   primal objective   LinearSVC objective   max |w diff|   test acc
   hinge              505          14.222027             14.222026        1.6e-07     0.9532
   squared_hinge      694          17.346577             17.346577        4.3e-08     0.9474

2. Which training points carry weight (C = 1)
   hinge SVM: 10 points inside or beyond the margin,
     16 on it, 372 outside it with no influence
   logistic regression: every point has weight; smallest 8.4e-22, median 8.6e-04
   test accuracy: hinge SVM 0.9532, logistic 0.9591

3. Losses as functions of the margin z = y f(x)
       z     0-1    hinge   squared hinge   logistic (log2)
    -2.0   1.000   3.000           9.000             3.069
    -1.0   1.000   2.000           4.000             1.895
     0.0   1.000   1.000           1.000             1.000
     1.0   0.000   0.000           0.000             0.452
     2.0   0.000   0.000           0.000             0.183
     3.0   0.000   0.000           0.000             0.070
```

**Reading it.**

- **Dual coordinate descent reaches liblinear’s optimum.** The primal objectives agree to six digits and the weights to 1.6 × 10⁻⁷. Without `random_state`, `LinearSVC` draws a new coordinate order on every fit, and the last digits change from run to run.
- **A penalized intercept is a different problem.** The hinge objective here, 14.2220, is slightly above the 14.1975 that `SVC` with a linear kernel reaches in `svm_smo.py` (its dual value, with the sign turned), because liblinear also pays b²/2 for the intercept. The two models give the same test accuracy here, but on data far from the origin a penalized intercept can bias the boundary, which is why liblinear has `intercept_scaling`.
- **Most points carry no weight.** 26 training points sit on or inside the margin; the other 372 have αᵢ = 0 and could be deleted without changing w. Logistic regression gives every point a positive weight in its gradient, from 8.4 × 10⁻²² up, with a median of 8.6 × 10⁻⁴. The difference rarely shows in accuracy (0.9532 against 0.9591) but decides how the methods scale and what they can return: logistic regression gives probabilities, the SVM a sparse set of examples.

### Kernels and kernel ridge regression: `kernels.py`

```python
"""Kernels as inner products: an explicit feature map against its kernel, the size of the
feature spaces, which similarity functions are valid kernels, and kernel ridge regression
from scratch against scikit-learn."""

from math import comb, factorial

import numpy as np
from numpy.typing import NDArray
from sklearn.kernel_ridge import KernelRidge
from sklearn.linear_model import Ridge

Array = NDArray[np.float64]
rng = np.random.default_rng(0)


def sq_dist(a: Array, b: Array) -> Array:
    return np.maximum(
        (a**2).sum(1)[:, None] + (b**2).sum(1)[None, :] - 2 * a @ b.T, 0.0
    )


print("1. The polynomial kernel (x.z + 1)^2 in two dimensions")
x, z = rng.normal(size=(5, 2)), rng.normal(size=(5, 2))


def phi(v: Array) -> Array:
    r2 = np.sqrt(2.0)
    return np.column_stack(
        [
            np.ones(len(v)),
            r2 * v[:, 0],
            r2 * v[:, 1],
            v[:, 0] ** 2,
            v[:, 1] ** 2,
            r2 * v[:, 0] * v[:, 1],
        ]
    )


k_direct = (x @ z.T + 1) ** 2
k_features = phi(x) @ phi(z).T
print(
    f"   6 explicit features; max |k(x, z) - phi(x).phi(z)| over 25 pairs = {np.abs(k_direct - k_features).max():.1e}"
)

print(
    "\n2. How many features a kernel stands for: monomials of degree <= d in p inputs, C(p + d, d)"
)
for p in (2, 30, 784):
    print(
        f"   p = {p:4d}:  "
        + "   ".join(f"d = {d}: {comb(p + d, d):,}" for d in (2, 3, 5))
    )
print(
    "   The RBF kernel has infinitely many: exp(-g|x-z|^2) = exp(-g|x|^2) exp(-g|z|^2) sum_k (2g)^k (x.z)^k / k!"
)
xs, zs, g = 1.0, 0.5, 1.0
exact = np.exp(-g * (xs - zs) ** 2)
print(f"   one dimension, x = {xs}, z = {zs}, gamma = {g}: k = {exact:.10f}")
for terms in (1, 2, 3, 5, 8, 12):
    approx = (
        np.exp(-g * xs**2)
        * np.exp(-g * zs**2)
        * sum((2 * g) ** k * (xs * zs) ** k / factorial(k) for k in range(terms))
    )
    print(
        f"     first {terms:2d} terms of the series: {approx:.10f}   error {abs(approx - exact):.1e}"
    )

print(
    "\n3. Is it a kernel? Smallest eigenvalue of the Gram matrix on 200 random points in 5-D"
)
pts = rng.normal(size=(200, 5))
dots = pts @ pts.T
grams = {
    "linear x.z": dots,
    "RBF, gamma = 0.5": np.exp(-0.5 * sq_dist(pts, pts)),
    "polynomial (x.z + 1)^3": (dots + 1) ** 3,
    "sum RBF + linear": np.exp(-0.5 * sq_dist(pts, pts)) + dots,
    "product RBF * polynomial": np.exp(-0.5 * sq_dist(pts, pts)) * (dots + 1) ** 3,
    "exp(x.z / 5)": np.exp(dots / 5),
    "sigmoid tanh(0.5 x.z - 1)": np.tanh(0.5 * dots - 1),
    "negative distance -|x - z|": -np.sqrt(sq_dist(pts, pts)),
}
for name, gram in grams.items():
    ev = np.linalg.eigvalsh(gram)
    rel = ev[0] / ev[-1]
    verdict = (
        "valid (no negative eigenvalues beyond rounding)"
        if rel > -1e-10
        else "NOT a kernel"
    )
    print(
        f"   {name:28} min eigenvalue {ev[0]:11.3e}  (relative {rel:9.1e})  {verdict}"
    )

print(
    "\n4. Kernel ridge regression from scratch: alpha = (K + lambda I)^-1 y, f(x) = sum alpha_i k(x_i, x)"
)
xt = np.sort(rng.uniform(-3, 3, 80))[:, None]
yt = np.sin(2 * xt[:, 0]) + rng.normal(scale=0.2, size=80)
xq = np.linspace(-3, 3, 200)[:, None]
for gamma, lam in ((1.0, 0.1), (10.0, 0.1), (0.05, 0.1), (1.0, 10.0)):
    K = np.exp(-gamma * sq_dist(xt, xt))
    a = np.linalg.solve(K + lam * np.eye(len(xt)), yt)
    f = np.exp(-gamma * sq_dist(xq, xt)) @ a
    sk = KernelRidge(alpha=lam, kernel="rbf", gamma=gamma).fit(xt, yt).predict(xq)
    rmse = np.sqrt(np.mean((f - np.sin(2 * xq[:, 0])) ** 2))
    print(
        f"   gamma {gamma:5}, lambda {lam:4}: max |ours - sklearn| {np.abs(f - sk).max():.1e};"
        f" RMSE against sin(2x) {rmse:.3f}"
    )

print(
    "\n5. With the linear kernel, kernel ridge is ridge regression: X'(XX' + lambda I)^-1 y = (X'X + lambda I)^-1 X'y"
)
xl = rng.normal(size=(50, 8))
yl = xl @ rng.normal(size=8) + rng.normal(scale=0.1, size=50)
a = np.linalg.solve(xl @ xl.T + 2.0 * np.eye(50), yl)
w_dual = xl.T @ a
w_primal = Ridge(alpha=2.0, fit_intercept=False, solver="cholesky").fit(xl, yl).coef_
print(
    f"   n = 50 points, p = 8 features: max |w_dual - w_ridge| = {np.abs(w_dual - w_primal).max():.1e}"
)
print(
    "   the dual solves a 50 x 50 system, the primal an 8 x 8 one: use whichever of n and p is smaller"
)
```

Output:

```text
1. The polynomial kernel (x.z + 1)^2 in two dimensions
   6 explicit features; max |k(x, z) - phi(x).phi(z)| over 25 pairs = 1.8e-15

2. How many features a kernel stands for: monomials of degree <= d in p inputs, C(p + d, d)
   p =    2:  d = 2: 6   d = 3: 10   d = 5: 21
   p =   30:  d = 2: 496   d = 3: 5,456   d = 5: 324,632
   p =  784:  d = 2: 308,505   d = 3: 80,931,145   d = 5: 2,515,874,132,157
   The RBF kernel has infinitely many: exp(-g|x-z|^2) = exp(-g|x|^2) exp(-g|z|^2) sum_k (2g)^k (x.z)^k / k!
   one dimension, x = 1.0, z = 0.5, gamma = 1.0: k = 0.7788007831
     first  1 terms of the series: 0.2865047969   error 4.9e-01
     first  2 terms of the series: 0.5730095937   error 2.1e-01
     first  3 terms of the series: 0.7162619922   error 6.3e-02
     first  5 terms of the series: 0.7759504915   error 2.9e-03
     first  8 terms of the series: 0.7787928010   error 8.0e-06
     first 12 terms of the series: 0.7788007824   error 6.5e-10

3. Is it a kernel? Smallest eigenvalue of the Gram matrix on 200 random points in 5-D
   linear x.z                   min eigenvalue  -9.323e-14  (relative  -3.8e-16)  valid (no negative eigenvalues beyond rounding)
   RBF, gamma = 0.5             min eigenvalue   4.819e-03  (relative   2.3e-04)  valid (no negative eigenvalues beyond rounding)
   polynomial (x.z + 1)^3       min eigenvalue  -2.973e-12  (relative  -2.0e-16)  valid (no negative eigenvalues beyond rounding)
   sum RBF + linear             min eigenvalue   4.829e-03  (relative   1.9e-05)  valid (no negative eigenvalues beyond rounding)
   product RBF * polynomial     min eigenvalue   4.426e-01  (relative   5.5e-05)  valid (no negative eigenvalues beyond rounding)
   exp(x.z / 5)                 min eigenvalue   3.289e-06  (relative   1.4e-08)  valid (no negative eigenvalues beyond rounding)
   sigmoid tanh(0.5 x.z - 1)    min eigenvalue  -1.114e+02  (relative  -2.3e+00)  NOT a kernel
   negative distance -|x - z|   min eigenvalue  -5.954e+02  (relative  -8.2e+00)  NOT a kernel

4. Kernel ridge regression from scratch: alpha = (K + lambda I)^-1 y, f(x) = sum alpha_i k(x_i, x)
   gamma   1.0, lambda  0.1: max |ours - sklearn| 8.0e-15; RMSE against sin(2x) 0.071
   gamma  10.0, lambda  0.1: max |ours - sklearn| 3.5e-14; RMSE against sin(2x) 0.110
   gamma  0.05, lambda  0.1: max |ours - sklearn| 2.4e-14; RMSE against sin(2x) 0.599
   gamma   1.0, lambda 10.0: max |ours - sklearn| 5.6e-16; RMSE against sin(2x) 0.396

5. With the linear kernel, kernel ridge is ridge regression: X'(XX' + lambda I)^-1 y = (X'X + lambda I)^-1 X'y
   n = 50 points, p = 8 features: max |w_dual - w_ridge| = 6.7e-16
   the dual solves a 50 x 50 system, the primal an 8 x 8 one: use whichever of n and p is smaller
```

**Reading it.**

- **The kernel is the dot product of the features.** Six explicit features reproduce (x·z + 1)² to 1.8 × 10⁻¹⁵. The √2 factors are what make the cross terms of the square come out right.
- **Feature spaces grow too fast to build.** A degree-3 polynomial kernel on the 784 pixels of a 28 × 28 image stands for 80,931,145 monomials, degree 5 for 2.5 trillion; the kernel computes their dot product with one dot product of 784 terms and a power. The RBF kernel is an infinite weighted sum of polynomial kernels: 8 terms of its series get within 8 × 10⁻⁶, 12 within 6.5 × 10⁻¹⁰.
- **Not every similarity is a kernel.** Sums, products and the exponential of kernels stay positive semidefinite, as the derivations layer proves; their smallest eigenvalues are positive or zero to rounding. The sigmoid, which scikit-learn offers as `kernel="sigmoid"`, has an eigenvalue of −111 on these points, and minus the distance one of −595. With such a function the dual is no longer convex, and the solver’s answer depends on where it starts.
- **Kernel ridge regression is one linear solve.** The from-scratch α = (K + λI)⁻¹y matches `KernelRidge` to 10⁻¹⁴. γ and λ do what C and γ do for the SVM: γ = 0.05 is too smooth for sin(2x) (error 0.599), λ = 10 shrinks too much (0.396), and γ = 1, λ = 0.1 fits best of the four (0.071).
- **Primal or dual, whichever is smaller.** With the linear kernel the dual solution Xᵀ(XXᵀ + λI)⁻¹y is ridge regression to 6.7 × 10⁻¹⁶: an n × n system against a p × p one.

## [L3] Derivations

Six derivations: why the margin is 2/‖w‖, the dual, what the KKT conditions say about each point and how b is found, the SMO step, the closed form of kernel ridge regression, and the rules that build new kernels from old ones.

### 1. The width of the street

The distance from a point x to the hyperplane w·x + b = 0 is |w·x + b|/‖w‖: move from x along the unit normal w/‖w‖ until f reaches 0, and f changes by ‖w‖ per unit of distance. With the scale fixed so that the closest points have |f| = 1, they lie at distance 1/‖w‖ on each side, and the street is 2/‖w‖ wide. Maximizing 2/‖w‖ is minimizing ‖w‖, and minimizing ½‖w‖² has the same minimizer with a smooth, convex objective.

### 2. The dual of the soft margin

Give each margin constraint a multiplier αᵢ ≥ 0 and each ξᵢ ≥ 0 a multiplier μᵢ ≥ 0:

```math
L(w, b, \xi, \alpha, \mu) = \tfrac12\|w\|^2 + C\sum_i \xi_i - \sum_i \alpha_i\bigl(y_i(w\cdot x_i + b) - 1 + \xi_i\bigr) - \sum_i \mu_i \xi_i
```

Setting the derivatives in the primal variables to zero gives

```math
\frac{\partial L}{\partial w} = 0 \Rightarrow w = \sum_i \alpha_i y_i x_i, \qquad
\frac{\partial L}{\partial b} = 0 \Rightarrow \sum_i \alpha_i y_i = 0, \qquad
\frac{\partial L}{\partial \xi_i} = 0 \Rightarrow \alpha_i = C - \mu_i \le C
```

Substituting back, the ξ terms cancel, b drops out because Σαᵢyᵢ = 0, and ½‖w‖² − Σᵢαᵢyᵢw·xᵢ = −½‖w‖², which leaves the dual of the formal setup: maximize Σαᵢ − ½Σᵢⱼαᵢαⱼyᵢyⱼxᵢ·xⱼ over 0 ≤ αᵢ ≤ C with Σαᵢyᵢ = 0. The primal is convex with affine constraints, so Slater’s condition holds and the two optimal values are equal (1.9). The box bound αᵢ ≤ C is all that remains of the slack variables: it caps how hard a single point can pull on w.

### 3. The KKT conditions, the three kinds of points, and b

At the optimum, complementary slackness says

```math
\alpha_i\bigl(y_i f(x_i) - 1 + \xi_i\bigr) = 0, \qquad \mu_i\,\xi_i = (C - \alpha_i)\,\xi_i = 0
```

If αᵢ = 0, then μᵢ = C > 0, so ξᵢ = 0 and yᵢf(xᵢ) ≥ 1: the point is outside the street. If 0 < αᵢ < C, then ξᵢ = 0 and the first bracket is 0, so yᵢf(xᵢ) = 1 exactly: a free support vector on the edge. If αᵢ = C, ξᵢ may be positive and yᵢf(xᵢ) = 1 − ξᵢ ≤ 1. That is the table of the formal setup.

Free support vectors give b. With yᵢf(xᵢ) = 1 and yᵢ² = 1, b = yᵢ − Σⱼαⱼyⱼk(xⱼ, xᵢ) for any of them. In terms of the gradient G = Qα − e that SMO keeps up to date, yᵢGᵢ = Σⱼαⱼyⱼk(xⱼ, xᵢ) − yᵢ = −b at every free support vector. libsvm, and `svm_smo.py`, therefore set b = −mean(yᵢGᵢ) over the free ones: averaging cancels part of the error left by stopping at a tolerance. When no αᵢ is free, b is only known to lie in an interval, and the midpoint is used.

One more identity follows for the hard margin. Summing αᵢyᵢf(xᵢ) = αᵢ over i and using Σαᵢyᵢ = 0 gives ‖w‖² = Σαᵢ. In the worked example Σαᵢ = 1/2 + 1/4 + 1/4 = 1 = ‖(1, 0)‖².

### 4. The SMO step

To keep Σαᵢyᵢ = 0, move two variables together: αᵢ → αᵢ + yᵢt and αⱼ → αⱼ − yⱼt. With d = yᵢeᵢ − yⱼeⱼ the minimized dual objective f(α) = ½αᵀQα − eᵀα changes along t as a parabola:

```math
f(\alpha + t d) = f(\alpha) + t\,(y_i G_i - y_j G_j) + \tfrac12 t^2 a_{ij}, \qquad
a_{ij} = K_{ii} + K_{jj} - 2K_{ij} = \|\varphi(x_i) - \varphi(x_j)\|^2
```

Its minimum is at t\* = −(yᵢGᵢ − yⱼGⱼ)/aᵢⱼ, where the objective falls by (yᵢGᵢ − yⱼGⱼ)²/(2aᵢⱼ). Clipping t so that both variables stay in \[0, C\] gives the four `if` branches of the code. The optimality condition of the whole problem is that no such pair can make progress:

```math
m(\alpha) = \max_{t \in I_{\mathrm{up}}} -y_t G_t \;\le\; M(\alpha) = \min_{t \in I_{\mathrm{low}}} -y_t G_t
```

where I\_up holds the indices whose yₜαₜ can still increase and I\_low those whose yₜαₜ can decrease. SMO stops when m(α) − M(α) < tol. It picks i as the index that attains m(α), and j as the partner with the largest predicted decrease (yᵢGᵢ − yⱼGⱼ)²/aᵢⱼ; that second choice is the second-order rule of Fan, Chen and Lin (2005). aᵢⱼ is a squared distance in feature space, so it is never negative for a valid kernel; the constant τ = 10⁻¹² only guards aᵢⱼ = 0, two identical points.

### 5. Kernel ridge regression in closed form

With features Φ (one row φ(xᵢ) per point), ridge regression minimizes ‖y − Φw‖² + λ‖w‖², so w = (ΦᵀΦ + λI)⁻¹Φᵀy. The push-through identity

```math
(\Phi^\top\Phi + \lambda I)\,\Phi^\top = \Phi^\top(\Phi\Phi^\top + \lambda I)
\;\Longrightarrow\;
w = \Phi^\top(\Phi\Phi^\top + \lambda I)^{-1} y = \Phi^\top \alpha, \qquad \alpha = (K + \lambda I)^{-1} y
```

turns a system in the feature dimension into one in n, and the prediction f(x) = φ(x)·w = Σαᵢφ(x)·φ(xᵢ) = Σαᵢk(xᵢ, x) needs only the kernel. For λ > 0, K + λI is positive definite, so the system has exactly one solution even when K is singular. `kernels.py` checks both forms against each other to 6.7 × 10⁻¹⁶.

### 6. Building kernels

A function is a kernel when all its Gram matrices are positive semidefinite, so rules about PSD matrices become rules about kernels. If k₁ and k₂ are kernels and c ≥ 0:

- **k₁ + k₂ and c·k₁** are kernels: vᵀ(K₁ + K₂)v = vᵀK₁v + vᵀK₂v ≥ 0.
- **k₁·k₂** is a kernel: the elementwise product of two PSD matrices is PSD (Schur’s product theorem). In features, φ(x) is the tensor product φ₁(x) ⊗ φ₂(x).
- **Any polynomial in k₁ with non-negative coefficients**, and by taking limits **exp(k₁)**, is a kernel.
- **g(x) k₁(x, z) g(z)** is a kernel for any function g: vᵀDKDv ≥ 0 with D diagonal.

From these, (x·z + r)ᵈ with r ≥ 0 is a kernel (a polynomial with non-negative coefficients in x·z), and so is the RBF kernel:

```math
e^{-\gamma\|x - z\|^2} = e^{-\gamma\|x\|^2}\; e^{2\gamma\, x\cdot z}\; e^{-\gamma\|z\|^2}
= g(x)\,\exp\bigl(2\gamma\, x\cdot z\bigr)\,g(z)
```

Expanding exp(2γ x·z) as Σ(2γ)ᵏ(x·z)ᵏ/k! shows an infinite weighted sum of polynomial kernels, which is the series `kernels.py` truncates. No rule covers tanh(γ x·z + r), and indeed it is not a kernel in general.

## [L3] In practice

Two scripts: the everyday workflow on small dense data, and the case where a linear SVM is usually the right tool, text.

### The workflow on dense data

`practice.py` covers six decisions: scaling, the C–γ grid and its honest evaluation, the shape of the validation curve, probabilities, several classes, and unequal classes.

```python
"""SVMs in a real workflow: scaling, choosing C and gamma inside cross-validation,
probabilities, several classes and unequal classes."""

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.datasets import (
    load_breast_cancer,
    load_digits,
    load_wine,
    make_classification,
)
from sklearn.metrics import brier_score_loss, log_loss, precision_score, recall_score
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
    validation_curve,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC

cv = StratifiedKFold(5, shuffle=True, random_state=0)

print("1. Scaling: 5-fold accuracy of an RBF SVM (C = 1, gamma = 'scale')")
for name, loader in (("wine", load_wine), ("breast cancer", load_breast_cancer)):
    x, y = loader(return_X_y=True)
    raw = cross_val_score(SVC(), x, y, cv=cv).mean()
    std = cross_val_score(make_pipeline(StandardScaler(), SVC()), x, y, cv=cv).mean()
    ratio = x.std(0).max() / x.std(0).min()
    print(
        f"   {name:13}  raw {raw:.4f}   standardized {std:.4f}   (largest/smallest feature sd {ratio:,.0f})"
    )

print("\n2. C and gamma by grid search inside cross-validation (breast cancer)")
x, y = load_breast_cancer(return_X_y=True)
pipe = make_pipeline(StandardScaler(), SVC())
grid = {"svc__C": 10.0 ** np.arange(-2, 4), "svc__gamma": 10.0 ** np.arange(-4, 2)}
search = GridSearchCV(pipe, grid, cv=cv).fit(x, y)
scores = search.cv_results_["mean_test_score"].reshape(6, 6)
print("   mean CV accuracy; rows C, columns gamma")
print("        C \\ gamma " + "".join(f"{g:>8g}" for g in grid["svc__gamma"]))
for c, row in zip(grid["svc__C"], scores, strict=True):
    print(f"   {c:14g} " + "".join(f"{s:8.4f}" for s in row))
best = search.best_params_
print(
    f"   best: C = {best['svc__C']:g}, gamma = {best['svc__gamma']:g}, CV accuracy {search.best_score_:.4f}"
)
outer = StratifiedKFold(5, shuffle=True, random_state=1)
nested = cross_val_score(GridSearchCV(pipe, grid, cv=cv), x, y, cv=outer)
print(
    f"   nested CV accuracy of the whole search: {nested.mean():.4f} (folds {np.round(nested, 4).tolist()})"
)

print("\n3. Validation curve over gamma (breast cancer, C = 10)")
gammas = 10.0 ** np.arange(-4, 1.01, 0.25)
train, test = validation_curve(
    make_pipeline(StandardScaler(), SVC(C=10.0)),
    x,
    y,
    param_name="svc__gamma",
    param_range=gammas,
    cv=cv,
)
n_sv = [
    make_pipeline(StandardScaler(), SVC(C=10.0, gamma=g)).fit(x, y)[-1].n_support_.sum()
    for g in gammas
]
rows = np.column_stack([gammas, train.mean(1), test.mean(1), n_sv])
print("      gamma   train acc   CV acc   support vectors (of 569)")
for r in rows[::2]:
    print(f"   {r[0]:8.4f}   {r[1]:9.4f}   {r[2]:6.4f}   {int(r[3]):6d}")
np.savetxt(
    "gamma_curve.csv",
    rows,
    delimiter=",",
    header="gamma,train_accuracy,cv_accuracy,support_vectors",
    comments="",
    fmt="%.6g",
)

print("\n4. Probabilities: calibrate the decision value (breast cancer, test 30%)")
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
svc = make_pipeline(StandardScaler(), SVC(C=10.0, gamma=0.01)).fit(x_tr, y_tr)
cal = CalibratedClassifierCV(
    make_pipeline(StandardScaler(), SVC(C=10.0, gamma=0.01)),
    method="sigmoid",
    cv=5,
    ensemble=False,
).fit(x_tr, y_tr)
proba = cal.predict_proba(x_te)[:, 1]
disagree = (svc.predict(x_te) != cal.predict(x_te)).sum()
f = svc.decision_function(x_te)
print(
    f"   decision values on the test set run from {f.min():.2f} to {f.max():.2f}: scores, not probabilities"
)
print(
    f"   sigmoid calibration: log loss {log_loss(y_te, proba):.4f}, Brier {brier_score_loss(y_te, proba):.4f}"
)
print(
    f"   test points where predict and the 0.5 threshold on the probability disagree: {disagree}"
)

print("\n5. Several classes (digits, 10 classes, test 30%)")
xd, yd = load_digits(return_X_y=True)
d_tr, d_te, yd_tr, yd_te = train_test_split(
    xd, yd, test_size=0.3, stratify=yd, random_state=0
)
ovo = make_pipeline(StandardScaler(), SVC()).fit(d_tr, yd_tr)
ovr = make_pipeline(
    StandardScaler(), LinearSVC(dual="auto", max_iter=10_000, random_state=0)
).fit(d_tr, yd_tr)
print(
    f"   SVC, RBF, one-vs-one: 45 binary problems, {ovo[-1].n_support_.sum()} support vectors in all,"
    f" test accuracy {ovo.score(d_te, yd_te):.4f}"
)
print(
    f"   LinearSVC, one-vs-rest: 10 binary problems, test accuracy {ovr.score(d_te, yd_te):.4f}"
)

print("\n6. Unequal classes: 5% positives, 4,000 points, test 50%")
xi, yi = make_classification(
    n_samples=4000,
    n_features=10,
    n_informative=4,
    weights=[0.95, 0.05],
    class_sep=0.8,
    random_state=0,
)
i_tr, i_te, yi_tr, yi_te = train_test_split(
    xi, yi, test_size=0.5, stratify=yi, random_state=0
)
for cw in (None, "balanced"):
    m = make_pipeline(StandardScaler(), SVC(class_weight=cw)).fit(i_tr, yi_tr)
    pred = m.predict(i_te)
    print(
        f"   class_weight={cw!s:9}  recall of the rare class {recall_score(yi_te, pred):.3f},"
        f" precision {precision_score(yi_te, pred):.3f}, accuracy {(pred == yi_te).mean():.4f}"
    )
```

Output (about 10 seconds):

```text
1. Scaling: 5-fold accuracy of an RBF SVM (C = 1, gamma = 'scale')
   wine           raw 0.6571   standardized 0.9830   (largest/smallest feature sd 2,530)
   breast cancer  raw 0.9210   standardized 0.9771   (largest/smallest feature sd 215,171)

2. C and gamma by grid search inside cross-validation (breast cancer)
   mean CV accuracy; rows C, columns gamma
        C \ gamma   0.0001   0.001    0.01     0.1       1      10
             0.01   0.6274  0.6274  0.6274  0.6274  0.6274  0.6274
              0.1   0.6274  0.7909  0.9456  0.9438  0.6274  0.6274
                1   0.7944  0.9455  0.9701  0.9596  0.6309  0.6274
               10   0.9455  0.9754  0.9789  0.9490  0.6309  0.6274
              100   0.9719  0.9807  0.9736  0.9508  0.6309  0.6274
             1000   0.9789  0.9719  0.9631  0.9508  0.6309  0.6274
   best: C = 100, gamma = 0.001, CV accuracy 0.9807
   nested CV accuracy of the whole search: 0.9754 (folds [0.9825, 0.9912, 0.9737, 0.9561, 0.9735])

3. Validation curve over gamma (breast cancer, C = 10)
      gamma   train acc   CV acc   support vectors (of 569)
     0.0001      0.9517   0.9455      199
     0.0003      0.9697   0.9631      138
     0.0010      0.9785   0.9754       99
     0.0032      0.9837   0.9824       73
     0.0100      0.9868   0.9789       64
     0.0316      0.9925   0.9771       92
     0.1000      1.0000   0.9490      204
     0.3162      1.0000   0.9227      440
     1.0000      1.0000   0.6309      568
     3.1623      1.0000   0.6274      569
    10.0000      1.0000   0.6274      569

4. Probabilities: calibrate the decision value (breast cancer, test 30%)
   decision values on the test set run from -5.91 to 4.73: scores, not probabilities
   sigmoid calibration: log loss 0.0917, Brier 0.0290
   test points where predict and the 0.5 threshold on the probability disagree: 2

5. Several classes (digits, 10 classes, test 30%)
   SVC, RBF, one-vs-one: 45 binary problems, 664 support vectors in all, test accuracy 0.9815
   LinearSVC, one-vs-rest: 10 binary problems, test accuracy 0.9500

6. Unequal classes: 5% positives, 4,000 points, test 50%
   class_weight=None       recall of the rare class 0.324, precision 1.000, accuracy 0.9625
   class_weight=balanced   recall of the rare class 0.658, precision 0.378, accuracy 0.9210
```

Reading the output:

- **Scaling decides the result.** On wine, whose feature standard deviations differ by a factor of 2,530, the RBF SVM gets 0.657 unscaled and 0.983 standardized; one feature (proline, which runs from about 300 to 1,700) dominates every distance. The scaler sits inside the pipeline, so each fold is scaled with its own training rows only.
- **C and γ trade off along a diagonal.** Good cells run from (C = 1000, γ = 0.0001) to (C = 1, γ = 0.01): a smoother kernel needs a larger C to bend the boundary enough. The bottom-right corner, γ ≥ 1, scores 0.627, the share of benign tumours: there every kernel value between different points is close to 0, so away from its training points f(x) is just b and the model predicts the majority class.
- **The winning grid score is optimistic.** The best cell scores 0.9807, but cross-validating the whole search, nested, gives 0.9754: picking the best of 36 cells on the same folds rewards luck (12.4).
- **The validation curve** (chart below) shows the textbook shape. Training accuracy climbs to 1 as γ grows; cross-validated accuracy peaks at γ = 0.0032 with 73 support vectors and collapses past γ = 0.3, where nearly every point becomes a support vector. The number of support vectors falls and then rises again, and its minimum, 64, sits close to the best γ.
- **Decision values are not probabilities.** They run from −5.91 to 4.73. A sigmoid fitted on cross-validated decision values (Platt scaling) gives probabilities with log loss 0.092 and Brier score 0.029. The fitted sigmoid does not pass exactly through 0.5 at f = 0, so on 2 test points `predict` and the 0.5 threshold on the probability disagree; that is why `SVC(probability=True)`, deprecated since scikit-learn 1.9, was confusing.
- **Several classes.** `SVC` trains one model per pair of classes, 45 for the 10 digits, and votes; `LinearSVC` trains one per class against the rest. The RBF kernel wins here, 0.9815 against 0.9500.
- **Unequal classes.** With 5% positives, the plain SVM finds a third of them (recall 0.324) and is never wrong when it does. `class_weight="balanced"` multiplies C by the inverse class frequency, which doubles recall to 0.658 at precision 0.378, while accuracy falls from 0.9625 to 0.9210: accuracy is the wrong yardstick here. Choose the threshold on the decision value from the costs (12.4).

![Training accuracy keeps rising with γ; cross-validated accuracy peaks near 0.003. gamma_curve.csv from practice.py · RBF SVM, C = 10, breast cancer, 569 tumours · 5-fold cross-validation](images/2-training-accuracy-keeps-rising-with-cross.png)

*gamma\_curve.csv from practice.py · RBF SVM, C = 10, breast cancer, 569 tumours · 5-fold cross-validation*

### Text: linear is usually enough

Joachims (1998) showed that SVMs suit text: many features, few of them in any document, and classes that are close to linearly separable. `text_svm.py` uses the movie-review data of 12.6 (NLTK's copy of Pang and Lee, 2004: 1,000 positive and 1,000 negative reviews).

```python
"""Linear SVMs on text (Joachims, 1998): the movie-review polarity data of Pang and Lee
(2004), as distributed with NLTK, against naive Bayes and logistic regression."""

import hashlib
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, cross_validate
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC, LinearSVC

URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/movie_reviews.zip"
SHA256 = "a41211ae685019137410268134db6a1a14428c89b671eb83056151a878539008"
archive = Path("data/movie_reviews.zip")
if not archive.exists():
    archive.parent.mkdir(exist_ok=True)
    urllib.request.urlretrieve(URL, archive)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest == SHA256, f"unexpected file: sha256 {digest}"

texts, labels = [], []
with zipfile.ZipFile(archive) as z:
    for name in sorted(z.namelist()):
        for label, folder in ((1, "/pos/"), (0, "/neg/")):
            if folder in name and name.endswith(".txt"):
                texts.append(z.read(name).decode("utf-8"))
                labels.append(label)
y = np.array(labels)
n_words = len(TfidfVectorizer().fit(texts).vocabulary_)
n_bigrams = len(TfidfVectorizer(ngram_range=(1, 2), min_df=2).fit(texts).vocabulary_)
print(
    f"{len(texts)} reviews, {n_words:,} distinct words; {n_bigrams:,} words and word pairs seen twice or more"
)

folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
print("\n1. Accuracy, 5-fold cross-validation (vectorizer fitted inside each fold)")
print("   model                                         accuracy   folds")
models = {
    "linear SVM, tf-idf words": make_pipeline(
        TfidfVectorizer(), LinearSVC(C=1.0, random_state=0)
    ),
    "linear SVM, tf-idf words and word pairs": make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2), LinearSVC(C=1.0, random_state=0)
    ),
    "linear SVM, word present (0/1)": make_pipeline(
        CountVectorizer(binary=True), LinearSVC(C=0.01, random_state=0)
    ),
    "RBF SVM, tf-idf words": make_pipeline(TfidfVectorizer(), SVC(C=10.0)),
    "logistic regression, tf-idf words": make_pipeline(
        TfidfVectorizer(), LogisticRegression(alpha=0.01, max_iter=5000)
    ),
    "multinomial naive Bayes, word counts": make_pipeline(
        CountVectorizer(), MultinomialNB()
    ),
}
for name, model in models.items():
    s = cross_val_score(model, texts, y, cv=folds)
    print(f"   {name:44}  {s.mean():.4f}   {np.round(s, 3).tolist()}")

print("\n2. The regularization constant C (linear SVM, tf-idf words)")
print("          C   train acc   CV acc   reviews with margin <= 1 (of 1,600 per fold)")
for C in (0.01, 0.1, 0.3, 1.0, 3.0, 10.0, 100.0):
    pipe = make_pipeline(
        TfidfVectorizer(), LinearSVC(C=C, max_iter=10_000, random_state=0)
    )
    r = cross_validate(
        pipe, texts, y, cv=folds, return_train_score=True, return_estimator=True
    )
    n_sv = []
    for est, (tr, _) in zip(r["estimator"], folds.split(texts, y), strict=True):
        vec, svm = est[0], est[-1]
        margins = (2 * y[tr] - 1) * svm.decision_function(
            vec.transform([texts[i] for i in tr])
        )
        n_sv.append((margins < 1 + 1e-9).sum())
    print(
        f"   {C:8g}   {r['train_score'].mean():9.4f}   {r['test_score'].mean():.4f}"
        f"   {np.mean(n_sv):8.0f}"
    )

print(
    "\n3. The words with the largest weights (linear SVM, tf-idf, C = 1, all 2,000 reviews)"
)
pipe = make_pipeline(TfidfVectorizer(), LinearSVC(C=1.0, random_state=0)).fit(texts, y)
vocab = np.array(pipe[0].get_feature_names_out())
w = pipe[-1].coef_[0]
order = np.argsort(w)
print("   positive: " + ", ".join(f"{vocab[i]} {w[i]:.2f}" for i in order[::-1][:12]))
print("   negative: " + ", ".join(f"{vocab[i]} {w[i]:.2f}" for i in order[:12]))
X_all = pipe[0].transform(texts)
margins = (2 * y - 1) * pipe[-1].decision_function(X_all)
in_sv = np.asarray(X_all[margins < 1].sum(axis=0)).ravel() > 0
print(
    f"   {(~in_sv).sum()} words occur only in reviews with margin of at least 1; their largest |weight| is"
    f" {np.abs(w[~in_sv]).max():.1e}, against a median |weight| of {np.median(np.abs(w[in_sv])):.1e} for the rest"
)
print(
    "   (w = sum alpha_i y_i x_i, and alpha_i = 0 for every review with margin above 1)"
)
```

Output (about 2 minutes, most of it the RBF SVM and the C sweep):

```text
2000 reviews, 39,659 distinct words; 139,448 words and word pairs seen twice or more

1. Accuracy, 5-fold cross-validation (vectorizer fitted inside each fold)
   model                                         accuracy   folds
   linear SVM, tf-idf words                      0.8550   [0.858, 0.852, 0.832, 0.852, 0.88]
   linear SVM, tf-idf words and word pairs       0.8595   [0.862, 0.852, 0.848, 0.848, 0.888]
   linear SVM, word present (0/1)                0.8540   [0.84, 0.845, 0.848, 0.85, 0.888]
   RBF SVM, tf-idf words                         0.8480   [0.842, 0.835, 0.84, 0.85, 0.872]
   logistic regression, tf-idf words             0.8585   [0.855, 0.858, 0.838, 0.85, 0.892]
   multinomial naive Bayes, word counts          0.8165   [0.828, 0.78, 0.8, 0.835, 0.84]

2. The regularization constant C (linear SVM, tf-idf words)
          C   train acc   CV acc   reviews with margin <= 1 (of 1,600 per fold)
       0.01      0.8914   0.7900       1600
        0.1      0.9559   0.8185       1600
        0.3      0.9904   0.8435       1592
          1      0.9999   0.8550       1534
          3      1.0000   0.8555       1444
         10      1.0000   0.8580       1379
        100      1.0000   0.8575       1349

3. The words with the largest weights (linear SVM, tf-idf, C = 1, all 2,000 reviews)
   positive: and 1.93, great 1.47, fun 1.42, well 1.33, quite 1.22, life 1.17, is 1.12, seen 1.12, also 1.10, as 1.10, very 1.07, see 1.05
   negative: bad -2.85, plot -1.77, worst -1.76, only -1.67, nothing -1.53, unfortunately -1.49, boring -1.43, script -1.38, have -1.35, supposed -1.33, any -1.26, no -1.24
   891 words occur only in reviews with margin of at least 1; their largest |weight| is 1.2e-17, against a median |weight| of 4.6e-02 for the rest
   (w = sum alpha_i y_i x_i, and alpha_i = 0 for every review with margin above 1)
```

Reading the output:

- **The linear models tie.** Linear SVM 0.855, with word pairs 0.860, logistic regression 0.859: the differences are smaller than the spread between folds (0.832 to 0.880 for one model). Naive Bayes trails at 0.817, as in 12.6.
- **The RBF kernel does not help** (0.848). With 39,659 dimensions and 1,600 training reviews, the classes are already linearly separable: training accuracy reaches 0.9999 at C = 1. A kernel adds flexibility the data cannot use, and costs a kernel matrix.
- **Text is not sparse in support vectors.** At C ≤ 0.1 every training review lies on or inside the margin, and even at C = 100, 1,349 of 1,600 do. The "few support vectors" story belongs to dense, well-separated data; on text, a linear SVM's appeal is its speed and accuracy.
- **C hardly matters past 1.** Cross-validated accuracy rises from 0.790 to 0.855 between C = 0.01 and 1 and then stays within 0.003, although training accuracy is already 1.
- **The weights read like a sentiment list,** with style words mixed in: "and" (1.93) and "is" are positive, "have" and "any" negative. They describe how these reviewers write, not what causes a good review.
- **w = Σαᵢyᵢxᵢ in action.** 891 words occur only in reviews whose margin is at least 1, so only reviews with αᵢ = 0 contain them, and their weights are zero up to rounding (1.2 × 10⁻¹⁷, against a median of 0.046 for the other words).

### Common mistakes

1. **Scaling outside the cross-validation.** Fit the scaler inside a pipeline, or the test folds leak into the training statistics.
2. **No scaling at all** before an RBF or polynomial kernel: the largest feature decides every distance (wine: 0.657 against 0.983).
3. **A grid that is too narrow or linear.** Search C and γ on log scales; if the best cell is on the edge of the grid, extend it.
4. **Reporting the best grid score as the expected accuracy.** Use nested cross-validation (0.9807 against 0.9754 here) or a held-out test set.
5. **Treating decision values as probabilities,** or relying on `probability=True`. Calibrate with `CalibratedClassifierCV(..., ensemble=False)` and check log loss or Brier score.
6. **`SVC(kernel="linear")` on large or sparse data.** `LinearSVC` solves nearly the same problem in time linear in the data.
7. **Ignoring convergence warnings from `LinearSVC`.** Scale the features, raise `max_iter`, or lower C; and set `random_state` if the results must be reproducible.
8. **Judging an imbalanced problem by accuracy.** Use recall, precision or a cost, and set the threshold on the decision value.
9. **Forgetting that the model stores training rows.** The support vectors are copies of training data, and they ship with the model.

## [L3–L4] Rust

Two crates. `svm-rs` has no dependencies: SMO with the same working-set rule and clipping as `svm_smo.py`, an LRU cache of kernel rows like libsvm’s, the decision function, and dual coordinate descent for the linear SVM. `svm-ext` checks linfa-svm against scikit-learn and against `svm-rs`. Both read the files that `export_for_rust.py` writes.

| Crate | Version | Role here |
| --- | --- | --- |
| `svm-rs` | this chapter | SMO with an LRU kernel cache, dual coordinate descent, 6 tests, timings |
| linfa | 0.9.0 | The `Dataset` type and the `Fit` and `Predict` traits |
| linfa-svm | 0.9.0 | Kernel SVMs for classification and regression, with a solver modelled on libsvm’s |
| ndarray | 0.16 | Arrays; linfa 0.9.0 needs 0.16, although 0.17.2 is the newest release |
| smartcore 0.9.1, libsvm-rs 0.9.0 | not used | Other SVM crates on crates.io |

### The solver

```rust
//! Support vector machines from scratch: the kernel SVM dual solved by SMO with libsvm's
//! second-order working-set selection and an LRU cache of kernel rows, and the linear SVM
//! solved by dual coordinate descent.

/// SplitMix64, a small and fast 64-bit generator (Steele, Lea and Flood, 2014).
pub struct SplitMix64(pub u64);

impl SplitMix64 {
    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform on [0, 1) with 53 random bits.
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// A random permutation of 0..n (Fisher-Yates).
    pub fn permutation(&mut self, n: usize) -> Vec<usize> {
        let mut p: Vec<usize> = (0..n).collect();
        for i in (1..n).rev() {
            let j = (self.next_u64() % (i as u64 + 1)) as usize;
            p.swap(i, j);
        }
        p
    }
}

/// Dot product with eight independent partial sums, which the compiler vectorizes.
pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    let (ca, ra) = a.as_chunks::<8>();
    let (cb, rb) = b.as_chunks::<8>();
    let mut acc = [0.0f64; 8];
    for (x, y) in ca.iter().zip(cb) {
        for lane in 0..8 {
            acc[lane] += x[lane] * y[lane];
        }
    }
    let mut total: f64 = acc.iter().sum();
    for (x, y) in ra.iter().zip(rb) {
        total += x * y;
    }
    total
}

/// Points stored row by row, with their squared norms for fast RBF evaluations.
pub struct Data {
    pub x: Vec<f64>,
    pub dim: usize,
    norms: Vec<f64>,
}

impl Data {
    pub fn new(x: Vec<f64>, dim: usize) -> Self {
        let norms = x.chunks_exact(dim).map(|r| dot(r, r)).collect();
        Self { x, dim, norms }
    }

    pub fn len(&self) -> usize {
        self.norms.len()
    }

    pub fn is_empty(&self) -> bool {
        self.norms.is_empty()
    }

    pub fn row(&self, i: usize) -> &[f64] {
        &self.x[i * self.dim..(i + 1) * self.dim]
    }
}

#[derive(Clone, Copy, Debug)]
pub enum Kernel {
    Linear,
    /// exp(-gamma |a - b|^2)
    Rbf {
        gamma: f64,
    },
    /// (gamma a.b + coef0)^degree
    Poly {
        gamma: f64,
        coef0: f64,
        degree: i32,
    },
}

impl Kernel {
    pub fn eval(&self, a: &[f64], b: &[f64]) -> f64 {
        self.eval_with_norms(a, dot(a, a), b, dot(b, b))
    }

    /// |a - b|^2 = |a|^2 + |b|^2 - 2 a.b, so one dot product per pair.
    fn eval_with_norms(&self, a: &[f64], na: f64, b: &[f64], nb: f64) -> f64 {
        match *self {
            Kernel::Linear => dot(a, b),
            Kernel::Rbf { gamma } => (-gamma * (na + nb - 2.0 * dot(a, b)).max(0.0)).exp(),
            Kernel::Poly {
                gamma,
                coef0,
                degree,
            } => (gamma * dot(a, b) + coef0).powi(degree),
        }
    }

    pub fn between(&self, data: &Data, i: usize, q: &[f64], nq: f64) -> f64 {
        self.eval_with_norms(data.row(i), data.norms[i], q, nq)
    }
}

/// Rows of Q, Q_ij = y_i y_j K(x_i, x_j), computed on demand and kept in a least recently
/// used cache of fixed size, as libsvm does: the full matrix has n^2 entries.
pub struct QCache<'a> {
    data: &'a Data,
    y: &'a [f64],
    kernel: Kernel,
    capacity: usize,
    rows: Vec<Vec<f64>>,
    owner: Vec<usize>,
    slot_of: Vec<usize>,
    last_used: Vec<u64>,
    clock: u64,
    pub computed: u64,
}

const NONE: usize = usize::MAX;

impl<'a> QCache<'a> {
    pub fn new(data: &'a Data, y: &'a [f64], kernel: Kernel, cache_bytes: usize) -> Self {
        let n = data.len();
        let capacity = (cache_bytes / (8 * n.max(1))).max(2);
        Self {
            data,
            y,
            kernel,
            capacity,
            rows: Vec::new(),
            owner: Vec::new(),
            slot_of: vec![NONE; n],
            last_used: Vec::new(),
            clock: 0,
            computed: 0,
        }
    }

    pub fn row(&mut self, i: usize) -> &[f64] {
        self.clock += 1;
        let slot = self.slot_of[i];
        if slot != NONE {
            self.last_used[slot] = self.clock;
            return &self.rows[slot];
        }
        let slot = if self.rows.len() < self.capacity {
            self.rows.push(vec![0.0; self.data.len()]);
            self.owner.push(i);
            self.last_used.push(0);
            self.rows.len() - 1
        } else {
            // evict the least recently used row
            let (s, _) = self
                .last_used
                .iter()
                .enumerate()
                .min_by_key(|&(_, t)| *t)
                .expect("capacity is at least 2");
            self.slot_of[self.owner[s]] = NONE;
            self.owner[s] = i;
            s
        };
        let (d, y, kernel) = (self.data, self.y, self.kernel);
        let (xi, ni) = (d.row(i), d.norms[i]);
        for (j, q) in self.rows[slot].iter_mut().enumerate() {
            *q = y[i] * y[j] * kernel.between(d, j, xi, ni);
        }
        self.computed += 1;
        self.slot_of[i] = slot;
        self.last_used[slot] = self.clock;
        &self.rows[slot]
    }
}

pub struct SvmModel {
    pub alpha: Vec<f64>,
    pub b: f64,
    pub iterations: usize,
    pub objective: f64,
    pub violation: f64,
    pub rows_computed: u64,
}

const TAU: f64 = 1e-12;

/// C-SVC dual: minimize 1/2 a'Qa - sum(a) subject to 0 <= a <= C and y'a = 0, by SMO with
/// the second-order working-set selection of Fan, Chen and Lin (2005).
pub fn smo(
    data: &Data,
    y: &[f64],
    kernel: Kernel,
    c: f64,
    tol: f64,
    cache_bytes: usize,
) -> SvmModel {
    let n = data.len();
    let mut cache = QCache::new(data, y, kernel, cache_bytes);
    let qd: Vec<f64> = (0..n)
        .map(|t| kernel.eval(data.row(t), data.row(t)))
        .collect();
    let mut a = vec![0.0; n];
    let mut g = vec![-1.0; n]; // gradient Qa - e at a = 0
    let mut iterations = 0;
    let violation = loop {
        // i: the index that most wants to increase y_i a_i
        let (mut g_max, mut i) = (f64::NEG_INFINITY, NONE);
        for t in 0..n {
            let up = if y[t] > 0.0 { a[t] < c } else { a[t] > 0.0 };
            if up && -y[t] * g[t] > g_max {
                g_max = -y[t] * g[t];
                i = t;
            }
        }
        let qi = cache.row(i);
        // j: the partner that gives the largest decrease of the quadratic model
        let (mut g_max2, mut j, mut best) = (f64::NEG_INFINITY, NONE, f64::INFINITY);
        for t in 0..n {
            let low = if y[t] > 0.0 { a[t] > 0.0 } else { a[t] < c };
            if !low {
                continue;
            }
            let yg = y[t] * g[t];
            g_max2 = g_max2.max(yg);
            let grad_diff = g_max + yg;
            if grad_diff > 0.0 {
                let mut quad = qd[i] + qd[t] - 2.0 * y[i] * y[t] * qi[t];
                if quad <= 0.0 {
                    quad = TAU;
                }
                let gain = -grad_diff * grad_diff / quad;
                if gain < best {
                    best = gain;
                    j = t;
                }
            }
        }
        if g_max + g_max2 < tol || j == NONE {
            break g_max + g_max2;
        }
        let qij = qi[j];
        let (ai, aj) = (a[i], a[j]);
        if y[i] != y[j] {
            let delta = (-g[i] - g[j]) / (qd[i] + qd[j] + 2.0 * qij).max(TAU);
            let diff = ai - aj;
            a[i] += delta;
            a[j] += delta;
            if diff > 0.0 {
                if a[j] < 0.0 {
                    (a[j], a[i]) = (0.0, diff);
                }
            } else if a[i] < 0.0 {
                (a[i], a[j]) = (0.0, -diff);
            }
            if diff > 0.0 {
                if a[i] > c {
                    (a[i], a[j]) = (c, c - diff);
                }
            } else if a[j] > c {
                (a[j], a[i]) = (c, c + diff);
            }
        } else {
            let delta = (g[i] - g[j]) / (qd[i] + qd[j] - 2.0 * qij).max(TAU);
            let total = ai + aj;
            a[i] -= delta;
            a[j] += delta;
            if total > c {
                if a[i] > c {
                    (a[i], a[j]) = (c, total - c);
                }
            } else if a[j] < 0.0 {
                (a[j], a[i]) = (0.0, total);
            }
            if total > c {
                if a[j] > c {
                    (a[j], a[i]) = (c, total - c);
                }
            } else if a[i] < 0.0 {
                (a[i], a[j]) = (0.0, total);
            }
        }
        let (di, dj) = (a[i] - ai, a[j] - aj);
        let qi = cache.row(i);
        g.iter_mut().zip(qi).for_each(|(gt, q)| *gt += q * di);
        let qj = cache.row(j);
        g.iter_mut().zip(qj).for_each(|(gt, q)| *gt += q * dj);
        iterations += 1;
    };
    let objective = 0.5
        * a.iter()
            .zip(&g)
            .map(|(at, gt)| at * (gt - 1.0))
            .sum::<f64>();
    // b from the free support vectors, where y_t f(x_t) = 1 holds exactly
    let (mut sum_free, mut n_free) = (0.0, 0);
    let (mut ub, mut lb) = (f64::INFINITY, f64::NEG_INFINITY);
    for t in 0..n {
        let yg = y[t] * g[t];
        if a[t] > 0.0 && a[t] < c {
            sum_free += yg;
            n_free += 1;
        } else if (a[t] >= c && y[t] < 0.0) || (a[t] <= 0.0 && y[t] > 0.0) {
            ub = ub.min(yg);
        } else {
            lb = lb.max(yg);
        }
    }
    let rho = if n_free > 0 {
        sum_free / n_free as f64
    } else {
        (ub + lb) / 2.0
    };
    SvmModel {
        alpha: a,
        b: -rho,
        iterations,
        objective,
        violation,
        rows_computed: cache.computed,
    }
}

/// f(q) = sum over support vectors of alpha_i y_i K(x_i, q) + b.
pub fn decision(model: &SvmModel, data: &Data, y: &[f64], kernel: Kernel, q: &[f64]) -> f64 {
    let nq = dot(q, q);
    let mut f = model.b;
    for (i, &ai) in model.alpha.iter().enumerate() {
        if ai > 0.0 {
            f += ai * y[i] * kernel.between(data, i, q, nq);
        }
    }
    f
}

/// Linear SVM with the hinge loss: minimize 1/2 |w|^2 + C sum max(0, 1 - y_i w.x_i) by dual
/// coordinate descent (Hsieh et al., 2008). A constant feature 1 is appended, so the last
/// weight is the intercept and is penalized, as in liblinear. Returns (w, dual alphas, epochs).
pub fn dcd_hinge(
    x: &[f64],
    dim: usize,
    y: &[f64],
    c: f64,
    tol: f64,
    max_epochs: usize,
    seed: u64,
) -> (Vec<f64>, Vec<f64>, usize) {
    let n = y.len();
    let row = |i: usize| &x[i * dim..(i + 1) * dim];
    let qd: Vec<f64> = (0..n).map(|i| dot(row(i), row(i)) + 1.0).collect();
    let mut a = vec![0.0; n];
    let mut w = vec![0.0; dim + 1];
    let mut rng = SplitMix64(seed);
    for epoch in 1..=max_epochs {
        let (mut pg_max, mut pg_min) = (f64::NEG_INFINITY, f64::INFINITY);
        for i in rng.permutation(n) {
            let xi = row(i);
            let g = y[i] * (dot(&w[..dim], xi) + w[dim]) - 1.0;
            let pg = if a[i] == 0.0 {
                g.min(0.0)
            } else if a[i] == c {
                g.max(0.0)
            } else {
                g
            };
            pg_max = pg_max.max(pg);
            pg_min = pg_min.min(pg);
            if pg != 0.0 {
                let new = (a[i] - g / qd[i]).clamp(0.0, c);
                let step = (new - a[i]) * y[i];
                w[..dim]
                    .iter_mut()
                    .zip(xi)
                    .for_each(|(wk, xk)| *wk += step * xk);
                w[dim] += step;
                a[i] = new;
            }
        }
        if pg_max - pg_min < tol {
            return (w, a, epoch);
        }
    }
    (w, a, max_epochs)
}

/// 1/2 |w|^2 + C sum max(0, 1 - y_i (w.x_i + b)), with the intercept in the penalty.
pub fn primal_hinge(w: &[f64], x: &[f64], dim: usize, y: &[f64], c: f64) -> f64 {
    let loss: f64 = x
        .chunks_exact(dim)
        .zip(y)
        .map(|(xi, yi)| (1.0 - yi * (dot(&w[..dim], xi) + w[dim])).max(0.0))
        .sum();
    0.5 * dot(w, w) + c * loss
}
```

Notes on the code:

- **Ownership shapes the cache.** `QCache::row` returns a borrow of the cache, so `smo` copies `qi[j]` into `qij` before it asks for row j, and asks for row i again for the gradient update: two live borrows of one `&mut` cache would not compile. libsvm, in C++, keeps raw pointers to both rows and must make sure neither is evicted in between.
- **The cache holds whole rows in f64**, at least two of them, evicting the least recently used. libsvm stores kernel values as `float` (`typedef float Qfloat` in svm.cpp), so the same number of bytes holds twice as many rows, at single precision.
- **There is no shrinking.** libsvm periodically sets aside variables that are likely to stay at 0 or C and computes rows only for the active ones; `svm-rs` always works on all n.
- **Ties go to the first index,** as in `svm_smo.py`; libsvm’s `>=` picks the last. The two from-scratch versions therefore make the same choices and take the same 156 iterations on breast cancer.
- **`dot` uses eight partial sums** over `as_chunks::<8>()`, which lets the compiler vectorize without `unsafe`; the RBF kernel needs one dot product per pair because the squared norms are stored.

### Tests

Six tests in `lib.rs`: the hard margin reproduces the hand solution of the worked example; a degree-2 kernel separates the points of the kernel example that no line can; on random problems the solution meets the box and equality constraints and the KKT conditions to the tolerance; a cache of two rows gives exactly the same α as a cache of all rows; the RBF shortcut through stored norms matches the definition; and dual coordinate descent closes the duality gap.

```text
running 6 tests
test tests::a_kernel_separates_what_a_line_cannot ... ok
test tests::a_tiny_cache_gives_identical_answers ... ok
test tests::dual_coordinate_descent_closes_the_duality_gap ... ok
test tests::hard_margin_matches_the_hand_solution ... ok
test tests::the_rbf_shortcut_matches_the_definition ... ok
test tests::the_solution_satisfies_the_constraints_and_kkt ... ok
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### The program

`main.rs` runs the worked example, compares the solver with scikit-learn on breast cancer, and times the RBF SVM on the synthetic data of `timings.py`.

```rust
use std::error::Error;
use std::time::Instant;
use svm_rs::{Data, Kernel, SvmModel, dcd_hinge, decision, dot, primal_hinge, smo};

/// Points row by row, the number of features, and the last column as labels.
type Labelled = (Vec<f64>, usize, Vec<f64>);

fn load(path: &str) -> Result<Labelled, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut x, mut y, mut dim) = (Vec::new(), Vec::new(), 0);
    for line in text.lines().filter(|l| !l.is_empty()) {
        let row: Vec<f64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        dim = row.len() - 1;
        x.extend_from_slice(&row[..dim]);
        y.push(row[dim]);
    }
    Ok((x, dim, y))
}

fn load_column(path: &str) -> Result<Vec<f64>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut out = Vec::new();
    for line in text.lines().filter(|l| !l.is_empty()) {
        for v in line.split(',') {
            out.push(v.parse()?);
        }
    }
    Ok(out)
}

/// Fastest of three runs in seconds, and the last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..3 {
        let t0 = Instant::now();
        out = Some(f());
        best = best.min(t0.elapsed().as_secs_f64());
    }
    (best, out.expect("ran at least once"))
}

fn accuracy(m: &SvmModel, d: &Data, y: &[f64], k: Kernel, x_te: &[f64], y_te: &[f64]) -> f64 {
    let dim = d.dim;
    let right = x_te
        .chunks_exact(dim)
        .zip(y_te)
        .filter(|(q, yt)| decision(m, d, y, k, q).signum() == **yt)
        .count();
    right as f64 / y_te.len() as f64
}

fn worked_example() {
    println!("worked example");
    let pts = vec![
        3.0, 1.0, 3.0, -1.0, 6.0, 1.0, 6.0, -1.0, 1.0, 0.0, 0.0, 1.0, 0.0, -1.0, -1.0, 0.0,
    ];
    let y = [1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0, -1.0];
    let d = Data::new(pts, 2);
    let m = smo(&d, &y, Kernel::Linear, 1e6, 1e-10, 1 << 20);
    let mut w = [0.0; 2];
    for (i, a) in m.alpha.iter().enumerate() {
        w[0] += a * y[i] * d.row(i)[0];
        w[1] += a * y[i] * d.row(i)[1];
    }
    let shown: Vec<String> = m.alpha.iter().map(|a| format!("{a:.4}")).collect();
    println!("  hard margin: alpha = [{}]", shown.join(", "));
    println!(
        "  w = ({:.6}, {:.6}), b = {:.6}, dual objective {:.6}, {} iterations",
        w[0], w[1], m.b, m.objective, m.iterations
    );
    let d1 = Data::new(vec![-2.0, -1.0, 1.0, 2.0], 1);
    let y1 = [1.0, -1.0, -1.0, 1.0];
    let k = Kernel::Poly {
        gamma: 1.0,
        coef0: 0.0,
        degree: 2,
    };
    let m1 = smo(&d1, &y1, k, 1e6, 1e-10, 1 << 20);
    let f: Vec<String> = [0.0, 1.5, 3.0]
        .iter()
        .map(|&x| format!("f({x}) = {:.6}", decision(&m1, &d1, &y1, k, &[x])))
        .collect();
    println!(
        "  kernel (x z)^2 on x = -2, -1, 1, 2: b = {:.6}; {}",
        m1.b,
        f.join(", ")
    );
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("\nagainst scikit-learn (files written by export_for_rust.py)");
    let (x_tr, dim, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, _, y_te) = load("../python/bc_test.csv")?;
    let params = load_column("../python/bc_svc_params.csv")?;
    let (c, gamma, b_sk) = (params[0], params[1], params[2]);
    let alpha_sk = load_column("../python/bc_svc_alpha.csv")?;
    let f_sk = load_column("../python/bc_svc_decision.csv")?;
    let d = Data::new(x_tr.clone(), dim);
    let k = Kernel::Rbf { gamma };
    let m = smo(&d, &y_tr, k, c, 1e-3, 200 << 20);
    let q_dot = |a: &[f64]| -> f64 {
        // 1/2 a'Qa - sum(a) for scikit-learn's alphas
        let mut v = 0.0;
        for i in 0..a.len() {
            if a[i] > 0.0 {
                for j in 0..a.len() {
                    if a[j] > 0.0 {
                        v += a[i] * a[j] * y_tr[i] * y_tr[j] * k.eval(d.row(i), d.row(j));
                    }
                }
            }
        }
        0.5 * v - a.iter().sum::<f64>()
    };
    let n_sv = m.alpha.iter().filter(|&&a| a > 0.0).count();
    let n_sv_sk = alpha_sk.iter().filter(|&&a| a > 0.0).count();
    let max_alpha = m
        .alpha
        .iter()
        .zip(&alpha_sk)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    let (mut agree, mut max_f) = (0, 0.0f64);
    for (q, fs) in x_te.chunks_exact(dim).zip(&f_sk) {
        let f = decision(&m, &d, &y_tr, k, q);
        agree += usize::from(f.signum() == fs.signum());
        max_f = max_f.max((f - fs).abs());
    }
    println!(
        "  breast cancer, RBF, C = {c}: {} iterations; dual objective {:.6} (sklearn {:.6})",
        m.iterations,
        m.objective,
        q_dot(&alpha_sk)
    );
    println!(
        "    support vectors {n_sv} (sklearn {n_sv_sk}); b = {:.6} (sklearn {b_sk:.6}); max |alpha diff| {max_alpha:.1e}",
        m.b
    );
    println!(
        "    test: predictions agree on {agree}/{}; max |f diff| {max_f:.1e}; accuracy {:.4}",
        y_te.len(),
        accuracy(&m, &d, &y_tr, k, &x_te, &y_te)
    );
    let w_sk = load_column("../python/bc_linear_w.csv")?;
    let (w, _, epochs) = dcd_hinge(&x_tr, dim, &y_tr, 1.0, 1e-6, 100_000, 0);
    let max_w = w
        .iter()
        .zip(&w_sk)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    let acc = x_te
        .chunks_exact(dim)
        .zip(&y_te)
        .filter(|(q, yt)| (dot(&w[..dim], q) + w[dim]).signum() == **yt)
        .count() as f64
        / y_te.len() as f64;
    println!(
        "  breast cancer, linear, hinge, C = 1: {epochs} epochs; primal objective {:.6} (LinearSVC {:.6}); max |w diff| {max_w:.1e}; accuracy {acc:.4}",
        primal_hinge(&w, &x_tr, dim, &y_tr, 1.0),
        primal_hinge(&w_sk, &x_tr, dim, &y_tr, 1.0)
    );
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let (x_all, dim, y_all) = load("../python/syn_train.csv")?;
    let (x_te, _, y_te) = load("../python/syn_test.csv")?;
    let k = Kernel::Rbf { gamma: 0.05 };
    println!(
        "\nRBF SVM, gamma = 0.05, C = 1, tol = 1e-3, 200 MB kernel cache, one thread; seconds, best of 3"
    );
    println!(
        "  test set {} points; synthetic data of timings.py",
        y_te.len()
    );
    println!(
        "       n        fit   iterations   rows computed   cached rows     SVs   predict    acc"
    );
    for n in [1000, 2000, 4000, 8000, 16000, 32000] {
        let d = Data::new(x_all[..n * dim].to_vec(), dim);
        let y = &y_all[..n];
        let (t_fit, m) = best_of(|| smo(&d, y, k, 1.0, 1e-3, 200 << 20));
        let (t_pred, acc) = best_of(|| accuracy(&m, &d, y, k, &x_te, &y_te));
        let n_sv = m.alpha.iter().filter(|&&a| a > 0.0).count();
        let capacity = ((200usize << 20) / (8 * n)).min(n);
        println!(
            "  {n:6}  {t_fit:9.3}  {:11}  {:14}  {capacity:12}  {n_sv:6}  {t_pred:8.3}  {acc:.4}",
            m.iterations, m.rows_computed
        );
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    worked_example();
    against_sklearn()?;
    timings()?;
    Ok(())
}
```

Output of `cargo run --release` (the fourth of the four runs):

```text
worked example
  hard margin: alpha = [0.2500, 0.2500, 0.0000, 0.0000, 0.5000, 0.0000, 0.0000, 0.0000]
  w = (1.000000, 0.000000), b = -2.000000, dual objective -0.500000, 30 iterations
  kernel (x z)^2 on x = -2, -1, 1, 2: b = -1.666667; f(0) = -1.666667, f(1.5) = -0.166667, f(3) = 4.333333

against scikit-learn (files written by export_for_rust.py)
  breast cancer, RBF, C = 1: 156 iterations; dual objective -42.768065 (sklearn -42.768062)
    support vectors 96 (sklearn 96); b = -0.267965 (sklearn -0.267985); max |alpha diff| 6.6e-3
    test: predictions agree on 171/171; max |f diff| 6.6e-4; accuracy 0.9532
  breast cancer, linear, hinge, C = 1: 301 epochs; primal objective 14.222027 (LinearSVC 14.222026); max |w diff| 8.8e-7; accuracy 0.9532

RBF SVM, gamma = 0.05, C = 1, tol = 1e-3, 200 MB kernel cache, one thread; seconds, best of 3
  test set 10000 points; synthetic data of timings.py
       n        fit   iterations   rows computed   cached rows     SVs   predict    acc
    1000      0.014         1083             801          1000     793     0.095  0.7575
    2000      0.063         2114            1488          2000    1455     0.174  0.7972
    4000      0.259         4086            2641          4000    2552     0.346  0.8285
    8000      1.220         7335            4702          3276    4389     0.731  0.8476
   16000      5.731        13500            9667          1638    7806     1.728  0.8678
   32000     30.848        24291           38728           819   13745     2.831  0.8827
```

The worked example comes out exactly: α = 1/4, 1/4 and 1/2, w = (1, 0), b = −2. The kernel (xz)² has one feature, x², where the worked example used two, x and x²; its x-weight was 0, so b = −5/3 and f(3) = 13/3 are the same.

### linfa-svm

```rust
//! linfa-svm 0.9.0 checked against scikit-learn and against svm-rs, and timed on the
//! synthetic data of timings.py.

use linfa::prelude::*;
use linfa_svm::Svm;
use ndarray::{Array1, Array2};
use std::error::Error;
use std::time::Instant;
use svm_rs::{Data, Kernel, decision, smo};

type Table = (Array2<f64>, Array1<f64>);

/// Comma-separated rows; the last column is the label (+1 or -1).
fn load(path: &str) -> Result<Table, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let dim = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), dim), |(i, j)| rows[i][j]);
    let y = rows.iter().map(|r| r[dim]).collect();
    Ok((x, y))
}

fn load_column(path: &str) -> Result<Vec<f64>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    Ok(text
        .lines()
        .filter(|l| !l.is_empty())
        .flat_map(|l| l.split(','))
        .map(str::parse)
        .collect::<Result<_, _>>()?)
}

fn fit(
    x: &Array2<f64>,
    y: &Array1<f64>,
    gamma: f64,
    eps: f64,
    shrinking: bool,
) -> Result<Svm<f64, bool>, Box<dyn Error>> {
    let targets: Array1<bool> = y.mapv(|v| v > 0.0);
    let data = Dataset::new(x.clone(), targets);
    Ok(Svm::<f64, bool>::params()
        .pos_neg_weights(1.0, 1.0)
        .gaussian_kernel(1.0 / gamma) // linfa: exp(-|x - z|^2 / eps), so eps = 1 / gamma
        .eps(eps)
        .shrinking(shrinking)
        .fit(&data)?)
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("linfa-svm 0.9.0 against scikit-learn and svm-rs (breast cancer, RBF, C = 1)");
    let (x_tr, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, y_te) = load("../python/bc_test.csv")?;
    let params = load_column("../python/bc_svc_params.csv")?;
    let gamma = params[1];
    let f_sk = load_column("../python/bc_svc_decision.csv")?;
    let alpha_sk = load_column("../python/bc_svc_alpha.csv")?;
    let d = Data::new(x_tr.iter().copied().collect(), x_tr.ncols());
    let ours = smo(
        &d,
        y_tr.as_slice().expect("contiguous"),
        Kernel::Rbf { gamma },
        1.0,
        1e-3,
        200 << 20,
    );
    for (label, eps) in [("tolerance 1e-3", 1e-3), ("default tolerance 1e-7", 1e-7)] {
        let m = fit(&x_tr, &y_tr, gamma, eps, false)?;
        let (mut agree_sk, mut agree_ours, mut max_f) = (0, 0, 0.0f64);
        for ((q, fs), i) in x_te.rows().into_iter().zip(&f_sk).zip(0..) {
            let f = m.weighted_sum(&q) - m.rho;
            let fo = decision(
                &ours,
                &d,
                y_tr.as_slice().expect("contiguous"),
                Kernel::Rbf { gamma },
                x_te.row(i).as_slice().expect("contiguous"),
            );
            agree_sk += usize::from(f.signum() == fs.signum());
            agree_ours += usize::from(f.signum() == fo.signum());
            max_f = max_f.max((f - fs).abs());
        }
        let max_alpha = m
            .alpha
            .iter()
            .zip(&alpha_sk)
            .map(|(a, s)| (a.abs() - s).abs())
            .fold(0.0, f64::max);
        let acc = x_te
            .rows()
            .into_iter()
            .zip(&y_te)
            .filter(|(q, yt)| (m.weighted_sum(q) - m.rho).signum() == **yt)
            .count() as f64
            / y_te.len() as f64;
        println!("  {label}: {m}");
        println!(
            "    support vectors {}; b = {:.6}; max |alpha diff| from sklearn {max_alpha:.1e}",
            m.nsupport(),
            -m.rho
        );
        println!(
            "    test: agrees with sklearn on {agree_sk}/{n}, with svm-rs on {agree_ours}/{n}; max |f diff| from sklearn {max_f:.1e}; accuracy {acc:.4}",
            n = y_te.len()
        );
    }
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let (x_all, y_all) = load("../python/syn_train.csv")?;
    let (x_te, y_te) = load("../python/syn_test.csv")?;
    println!(
        "\nlinfa-svm, RBF, gamma = 0.05, C = 1, tolerance 1e-3, no shrinking, dense kernel matrix; seconds, best of 3"
    );
    println!("       n   kernel matrix MB        fit     SVs   predict    acc");
    for n in [1000usize, 2000, 4000, 8000, 16000] {
        let x = x_all.slice(ndarray::s![..n, ..]).to_owned();
        let y = y_all.slice(ndarray::s![..n]).to_owned();
        let mut best = f64::INFINITY;
        let mut model = None;
        for _ in 0..3 {
            let t0 = Instant::now();
            model = Some(fit(&x, &y, 0.05, 1e-3, false)?);
            best = best.min(t0.elapsed().as_secs_f64());
        }
        let m = model.expect("fitted three times");
        let mut t_pred = f64::INFINITY;
        let mut acc = 0.0;
        for _ in 0..3 {
            let t0 = Instant::now();
            let right = x_te
                .rows()
                .into_iter()
                .zip(&y_te)
                .filter(|(q, yt)| (m.weighted_sum(q) - m.rho).signum() == **yt)
                .count();
            t_pred = t_pred.min(t0.elapsed().as_secs_f64());
            acc = right as f64 / y_te.len() as f64;
        }
        let mb = (n * n * 8) as f64 / 1e6;
        println!(
            "  {n:6}  {mb:17.0}  {best:9.3}  {:6}  {t_pred:8.3}  {acc:.4}",
            m.nsupport()
        );
    }
    Ok(())
}

/// linfa-svm's shrinking loop iterates over `0..nactive` computed once, while it lowers
/// `nactive` inside the loop; libsvm re-checks `i < active_size` on every pass. The count
/// can then fall below zero, which wraps around in a release build.
fn shrinking() -> Result<(), Box<dyn Error>> {
    let (x_all, y_all) = load("../python/syn_train.csv")?;
    println!("\nlinfa-svm with shrinking(true), synthetic data, RBF, gamma = 0.05, C = 1");
    let default_hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    for n in [300usize, 1000, 4000] {
        let x = x_all.slice(ndarray::s![..n, ..]).to_owned();
        let y = y_all.slice(ndarray::s![..n]).to_owned();
        let outcome =
            std::panic::catch_unwind(|| fit(&x, &y, 0.05, 1e-3, true).map(|m| m.nsupport()));
        match outcome {
            Ok(Ok(sv)) => println!("  n = {n:5}: fitted, {sv} support vectors"),
            Ok(Err(e)) => println!("  n = {n:5}: error {e}"),
            Err(p) => {
                let msg = p
                    .downcast_ref::<String>()
                    .cloned()
                    .unwrap_or_else(|| "unknown panic".to_string());
                println!("  n = {n:5}: panicked: {msg}");
            }
        }
    }
    std::panic::set_hook(default_hook);
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    against_sklearn()?;
    shrinking()?;
    timings()?;
    Ok(())
}
```

Output (the fourth run):

```text
linfa-svm 0.9.0 against scikit-learn and svm-rs (breast cancer, RBF, C = 1)
  tolerance 1e-3: Exited after 183 iterations with obj = -42.76806077611324 and 96 support vectors
    support vectors 96; b = -0.268008; max |alpha diff| from sklearn 9.9e-3
    test: agrees with sklearn on 171/171, with svm-rs on 171/171; max |f diff| from sklearn 6.8e-4; accuracy 0.9532
  default tolerance 1e-7: Exited after 408 iterations with obj = -42.768068164633476 and 96 support vectors
    support vectors 96; b = -0.268021; max |alpha diff| from sklearn 4.5e-3
    test: agrees with sklearn on 171/171, with svm-rs on 171/171; max |f diff| from sklearn 4.1e-4; accuracy 0.9532

linfa-svm with shrinking(true), synthetic data, RBF, gamma = 0.05, C = 1
  n =   300: panicked: index out of bounds: the len is 300 but the index is 18446744073709551615
  n =  1000: panicked: index out of bounds: the len is 1000 but the index is 18446744073709551615
  n =  4000: panicked: index out of bounds: the len is 4000 but the index is 18446744073709551615

linfa-svm, RBF, gamma = 0.05, C = 1, tolerance 1e-3, no shrinking, dense kernel matrix; seconds, best of 3
       n   kernel matrix MB        fit     SVs   predict    acc
    1000                  8      0.027     793     0.118  0.7573
    2000                 32      0.237    1455     0.245  0.7972
    4000                128      1.196    2552     0.379  0.8284
    8000                512      5.518    4389     0.802  0.8477
   16000               2048     25.823    7807     1.541  0.8678
```

### What the Rust runs show

- **Same problem, same answer.** All three solvers reach the dual objective −42.76806 to within 10⁻⁵, choose the same 96 support vectors and agree with scikit-learn on all 171 test predictions. Individual α values differ by up to 6.6 × 10⁻³ (`svm-rs`) and 9.9 × 10⁻³ (linfa at its tolerance 10⁻³), and decision values by under 7 × 10⁻⁴: the dual is flat in some directions, and libsvm computes its kernel values in single precision. Tightening linfa to its default 10⁻⁷ takes 408 instead of 183 iterations and moves the objective by 7 × 10⁻⁶.
- **linfa-svm’s shrinking panics.** With `shrinking(true)` it stops with “index out of bounds” at index 18446744073709551615, which is usize::MAX, on every training set tried (n = 300, 1000 and 4000). Its shrinking loop iterates over `0..nactive` with the bound fixed when the loop starts, while the body lowers the number of active variables; libsvm re-checks `i < active_size` on every pass. Shrinking is off by default in linfa-svm, so the default settings work.
- **linfa-svm stores the whole kernel matrix:** n² f64 values, 2 GB at n = 16,000, which is why its timings stop there.

Times on the synthetic data, ranges over the four runs, seconds (each cell the best of 3 calls; scikit-learn’s times include the scaler, and its `SVC` shrinks by default):

| n | fit: scikit-learn `SVC` | fit: `svm-rs` | fit: linfa-svm | predict 10,000: scikit-learn | predict: `svm-rs` | predict: linfa-svm |
| --- | --- | --- | --- | --- | --- | --- |
| 1,000 | 0.018–0.019 | 0.014 | 0.024–0.027 | 0.271–0.277 | 0.092–0.096 | 0.104–0.118 |
| 2,000 | 0.063–0.067 | 0.055–0.063 | 0.154–0.237 | 0.482–0.527 | 0.173–0.175 | 0.201–0.362 |
| 4,000 | 0.230–0.248 | 0.238–0.259 | 1.140–1.284 | 0.845–0.873 | 0.331–0.353 | 0.373–0.395 |
| 8,000 | 0.861–0.920 | 1.217–1.310 | 5.518–6.053 | 1.438–1.481 | 0.664–0.731 | 0.755–0.802 |
| 16,000 | 3.671–4.717 | 5.171–5.731 | 24.557–25.823 | 2.617–2.682 | 1.657–1.828 | 1.477–1.650 |
| 32,000 | 15.830–17.292 | 29.358–30.848 | — | 4.668–5.058 | 2.831–3.431 | — |

- **Training: `svm-rs` keeps up with libsvm while the cache holds all rows.** Up to n = 4,000 the 200 MB cache holds every row and the two are level. At 32,000 it holds 819 rows in f64, and `svm-rs` computes 38,728 rows, more than there are points, because evicted rows are needed again; it is then about twice as slow as libsvm, whose float cache holds twice as many rows and which, with shrinking, computes each row only for the active variables. Caching and shrinking are what an SMO implementation lives on at scale.
- **linfa-svm trains 5 to 7 times slower than scikit-learn from n = 4,000 on,** without shrinking and with the full kernel matrix in memory.
- **Prediction is where Rust wins here:** `svm-rs` and linfa-svm predict the 10,000 test points 1.3 to 3 times faster than scikit-learn. The work is the same, one kernel value per support vector and test point; `svm-rs` stores each point’s squared norm, so a kernel value costs one dot product.

## [L4] Theory and proofs

Five results: the Hilbert space behind every kernel, the representer theorem, the leave-one-out bound, margin bounds through Rademacher complexity, and universal consistency. `theory.py` then tests each claim.

### 1. Reproducing kernel Hilbert spaces

*Theorem* (Moore–Aronszajn; Aronszajn, 1950). For every positive semidefinite kernel k on a set X there is exactly one Hilbert space H of functions on X such that k(·, x) ∈ H for every x and

```math
f(x) = \langle f,\; k(\cdot, x) \rangle_{\mathcal H} \qquad \text{for every } f \in \mathcal H,\ x \in X
```

This *reproducing property* names the space: a reproducing kernel Hilbert space (RKHS). The construction is short. Take finite combinations f = Σaᵢk(·, xᵢ), define ⟨Σaᵢk(·, xᵢ), Σbⱼk(·, zⱼ)⟩ = ΣΣaᵢbⱼk(xᵢ, zⱼ), which is a valid inner product exactly because every Gram matrix is positive semidefinite, and complete the space. With φ(x) = k(·, x) as the feature map, ⟨φ(x), φ(z)⟩ = k(x, z): every kernel is a dot product, and the features are functions. For f = Σαᵢk(·, xᵢ) the norm is ‖f‖² = α⊤Kα, and it measures roughness. For the RBF kernel, a small norm means a function whose Fourier transform decays fast, which is to say a smooth one.

Mercer’s theorem (1909) gives the features explicitly when k is continuous on a compact set: k(x, z) = Σⱼλⱼeⱼ(x)eⱼ(z) with λⱼ ≥ 0 the eigenvalues and eⱼ the eigenfunctions of the integral operator f ↦ ∫k(·, z)f(z)dz, so φ(x) = (√λⱼ eⱼ(x))ⱼ. In this language the SVM is

```math
\min_{f \in \mathcal H,\; b}\ \tfrac12\|f\|_{\mathcal H}^2 + C\sum_{i=1}^n \max\bigl(0,\ 1 - y_i\,(f(x_i) + b)\bigr)
```

### 2. The representer theorem

*Theorem* (Kimeldorf and Wahba, 1971; in this generality Schölkopf, Herbrich and Smola, 2001). Let L be any function of the training values (xᵢ, yᵢ, f(xᵢ)) and Ω any strictly increasing function. Every minimizer over f ∈ H of L(…) + Ω(‖f‖) has the form

```math
f = \sum_{i=1}^n \alpha_i\, k(\cdot, x_i)
```

*Proof.* Split f = f∥ + f⊥, with f∥ in the span of k(·, x₁), …, k(·, xₙ) and f⊥ orthogonal to it. By the reproducing property f(xᵢ) = ⟨f∥ + f⊥, k(·, xᵢ)⟩ = f∥(xᵢ), so the loss does not see f⊥. But ‖f‖² = ‖f∥‖² + ‖f⊥‖², so any f⊥ ≠ 0 strictly increases Ω. A minimizer therefore has f⊥ = 0. ∎

The theorem is why a search over an infinite-dimensional space becomes a problem in n numbers, why kernel methods cost at least n² to train, and why a kernel model must keep its training points (all of them for kernel ridge, the support vectors for an SVM) to predict.

### 3. The leave-one-out bound

*Theorem* (Vapnik). For an SVM trained on n points, the leave-one-out error is at most (number of support vectors)/n.

*Proof.* Remove a point xᵢ with αᵢ = 0. The remaining α still satisfy Σαⱼyⱼ = 0 and the box constraints, and the KKT conditions of every other point are unchanged, because w and b are unchanged. So the old solution is optimal for the n − 1 points. The removed point had yᵢf(xᵢ) ≥ 1 > 0, so it is classified correctly when left out. Leave-one-out errors can happen only at support vectors. ∎

Taking expectations gives E\[error of the SVM on n − 1 points\] ≤ E\[#SV\]/n: a model that rests on few points generalizes, whatever the dimension of its feature space.

### 4. Margin bounds

From 12.5: a bound on the Rademacher complexity of a class bounds its generalization gap. For the RKHS ball {f : ‖f‖ ≤ B},

```math
\hat{\mathfrak R}_n = \frac1n\,\mathbb E_\sigma \sup_{\|f\| \le B} \sum_i \sigma_i f(x_i)
= \frac{B}{n}\,\mathbb E_\sigma \Bigl\|\sum_i \sigma_i\,\varphi(x_i)\Bigr\|
\le \frac{B}{n}\sqrt{\sum_i k(x_i, x_i)}
```

by the reproducing property, Cauchy–Schwarz and Jensen (Bartlett and Mendelson, 2002). Combined with the margin loss, which counts a point as an error when its margin is below 1, this gives, with probability at least 1 − δ, for every f in the ball (in the form of Mohri, Rostamizadeh and Talwalkar, 2018):

```math
P\bigl(y f(x) \le 0\bigr) \;\le\; \frac1n\,\#\{i : y_i f(x_i) \lt 1\} + \frac{2B}{n}\sqrt{\sum_i k(x_i, x_i)} + 3\sqrt{\frac{\log(2/\delta)}{2n}}
```

The dimension of the feature space appears nowhere, only the norm B and the size of the kernel on the data: for the RBF kernel k(x, x) = 1, and the middle term is 2B/√n. This is the precise sense in which a large margin, a small ‖w‖ for data of a given size, controls overfitting.

### 5. Universal consistency

The hinge loss is *classification-calibrated* (Zhang, 2004; Bartlett, Jordan and McAuliffe, 2006). Write η(x) = P(y = 1 | x). The expected hinge loss at x is minimized by f(x) = sign(2η(x) − 1), the Bayes classifier itself, and driving the hinge risk to its minimum drives the classification error to the Bayes error. The minimizer is the sign, not η: an SVM estimates the boundary, not probabilities, which is why its scores need calibrating (in practice).

The RBF kernel is *universal* (Steinwart, 2001): on a compact set its RKHS is dense in the continuous functions, so the class can approach any boundary. Together: with an RBF kernel and C growing with n at a suitable rate, neither too fast nor too slow, the SVM’s error converges to the Bayes error for every distribution (Steinwart, 2005). Like k-NN in 12.6, the RBF SVM is universally consistent; unlike k-NN, it gets there with a model made of support vectors only.

### Testing the theory: `theory.py`

```python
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
```

Output:

```text
1. The kernel trick and the representer theorem
   kernel (x.z + 1)^2 against a linear SVM on the 6 explicit features of the same kernel:
   max |w_explicit - sum alpha_i y_i phi(x_i)| = 1.6e-09;
   intercepts -10.814032 and -10.814032; 19 support vectors of 200 points

2. Leave-one-out error is at most (number of support vectors) / n
        C   gamma   support vectors   #SV / n   LOO error   10-fold error
        1    0.01               111    0.1951      0.0211          0.0299
       10    0.01                64    0.1125      0.0211          0.0211
      100   0.001                52    0.0914      0.0228          0.0246
       10     0.3               434    0.7627      0.0791          0.0791
   refitting without each of 5 non-support vectors changes f by at most 0.0e+00

3. A margin bound: with probability 0.95, for every f with |f|_H <= B,
   P(error) <= (share of training margins < 1) + 2 B sqrt(sum k(x_i, x_i)) / n + 3 sqrt(log(2/0.05) / 2n)
        C   |f|_H = B   margins < 1   complexity term   confidence term   bound   test error (10-fold)
      0.1        3.46        0.4042            0.2905            0.1708   0.866   0.0527
        1        7.47        0.1757            0.6259            0.1708   0.972   0.0299
       10       14.75        0.0791            1.2364            0.1708   1.486   0.0211
      100       35.53        0.0527            2.9790            0.1708   3.203   0.0247
   (B is chosen after seeing the data; a union bound over a grid of B adds a little more)

4. Capacity: random labels on breast cancer
   RBF, C = 1e4, gamma = 1  training accuracy 1.0000, 5-fold accuracy 0.6345
   linear, C = 1e4          training accuracy 0.6432, 5-fold accuracy 0.5976

5. Learning curve against the Bayes error: N(0, I) against N(0, 9I) in 2-D, equal priors
   Bayes rule |x|^2 < 4.9438, Bayes error 0.1623
        n   RBF SVM (C, gamma by 5-fold CV)   linear SVM   mean over 5 training sets
       50                            0.1845       0.5017
      100                            0.1872       0.4971
      200                            0.1783       0.4895
      400                            0.1672       0.5059
      800                            0.1655       0.4405
     1600                            0.1647       0.4226
     3200                            0.1624       0.4987
```

**Reading it.**

- **The kernel trick is exact, and the solution lies in the span.** A polynomial-kernel SVM and a linear SVM on the kernel’s six explicit features find the same w to 1.6 × 10⁻⁹ and the same intercept, and the kernel SVM’s w is the combination Σαᵢyᵢφ(xᵢ) of 19 of the 200 points, as the representer theorem says.
- **The leave-one-out bound holds, and its proof shows.** Every LOO error is below #SV/n, from 0.0211 against 0.1125 to 0.0791 against 0.7627. Refitting without a non-support vector changes the decision function by exactly 0. The bound is only as good as the model is sparse: the three settings with 52 to 111 support vectors have errors near 2%, while γ = 0.3, which turns 434 of the 569 points into support vectors, has a bound of 0.76 and an error of 7.9%.
- **The margin bound points the right way and is loose.** Raising C shrinks the share of margin violations, from 0.40 to 0.05, but grows ‖f‖ from 3.5 to 35.5, and the bound goes from 0.866 to 3.2. Only C = 0.1 gives a bound below 1, and even it is 16 times the measured error. As in 12.5, such bounds explain which way complexity pushes, not how large the error is.
- **Capacity is not the issue; the margin is.** With C = 10⁴ and γ = 1 the RBF SVM fits randomly permuted labels perfectly, and in cross-validation it scores 0.6345, which is what predicting the majority class gives (357 of 569 tumours are benign). An infinite-dimensional feature space can memorize anything, so what protects the SVM on real data is the regularization in C and γ, chosen by validation.
- **Consistency, measured.** No line separates the nested classes, and the linear SVM stays near 0.5 (0.42 to 0.51). The RBF SVM, with C and γ chosen by 5-fold cross-validation, falls from 0.1845 at n = 50 to 0.1624 at n = 3,200, against a Bayes error of 0.1623.

![With C and γ chosen by cross-validation, the RBF SVM falls to the Bayes error. learning_curve.csv from theory.py · n = 50 to 3,200 training points · 20,000 test points · 5 training sets per size](images/3-with-c-and-chosen-by-cross.png)

*learning\_curve.csv from theory.py · n = 50 to 3,200 training points · 20,000 test points · 5 training sets per size*

## [L4] At scale and in production

A kernel SVM has three costs that grow with n: the kernel matrix needs n² numbers, training takes between n² and n³ time, and every prediction evaluates the kernel once per support vector, and support vectors grow with n on noisy data. This section measures all three on one thread.

### Memory: the kernel matrix

In f64, the full matrix takes 8n² bytes: 0.8 GB at n = 10,000, 80 GB at 100,000 and 8 TB at a million. No solver stores it beyond small n. libsvm computes rows on demand and keeps recent ones in a cache (`cache_size`, 200 MB by default in scikit-learn); linfa-svm stores the whole matrix, which is why its timings in the Rust section stop at 16,000 points (2 GB).

### Time: exact against approximate

`timings.py` times the exact RBF SVM against a linear SVM and against a linear SVM on 1,000 Nyström features, for n = 1,000 to 32,000, then compares Nyström with random Fourier features at n = 16,000. The data are 20 features with 4 clusters per class and 2% flipped labels, so the boundary is not linear.

```python
"""Kernel SVMs at scale, on one thread: training and prediction time of an exact RBF SVM
as n grows, against a linear SVM and against linear SVMs on approximate kernel features
(Nystroem; random Fourier features)."""

import time
from collections.abc import Callable
from functools import partial
from typing import Any

from sklearn.datasets import make_classification
from sklearn.kernel_approximation import Nystroem, RBFSampler
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC
from threadpoolctl import threadpool_limits

GAMMA = 0.05  # scikit-learn's gamma="scale" for 20 standardized features: 1 / (20 * 1)


def best_of(f: Callable[[], Any], repeat: int = 3) -> tuple[float, Any]:
    """Fastest of `repeat` calls in seconds, and the last call's result."""
    times, out = [], None
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - t0)
    return min(times), out


def exact(x: Any, y: Any) -> Pipeline:
    return make_pipeline(StandardScaler(), SVC(gamma=GAMMA)).fit(x, y)


def linear(x: Any, y: Any) -> Pipeline:
    return make_pipeline(StandardScaler(), LinearSVC(random_state=0)).fit(x, y)


def approx(kind: str, components: int, x: Any, y: Any) -> Pipeline:
    feats = (
        Nystroem(gamma=GAMMA, n_components=components, random_state=0)
        if kind == "nystroem"
        else RBFSampler(gamma=GAMMA, n_components=components, random_state=0)
    )
    return make_pipeline(StandardScaler(), feats, LinearSVC(random_state=0)).fit(x, y)


x, y = make_classification(
    n_samples=42_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    class_sep=1.0,
    flip_y=0.02,
    random_state=0,
)
x_test, y_test = x[32_000:], y[32_000:]

with threadpool_limits(limits=1):
    print(
        "1. Time against n: 20 features, 2 classes, 10,000 test points; seconds, best of 3"
    )
    print(
        "       n   RBF SVM: fit  predict    SVs     acc   linear: fit     acc   Nystroem 1000: fit  predict     acc"
    )
    for n in (1000, 2000, 4000, 8000, 16000, 32000):
        xt, yt = x[:n], y[:n]
        t_fit, svc = best_of(partial(exact, xt, yt))
        t_pred, pred = best_of(partial(svc.predict, x_test))
        t_lin, lin = best_of(partial(linear, xt, yt))
        t_ny, ny = best_of(partial(approx, "nystroem", 1000, xt, yt))
        t_nyp, ny_pred = best_of(partial(ny.predict, x_test))
        print(
            f"   {n:6d}   {t_fit:11.3f}  {t_pred:7.3f}  {svc[-1].n_support_.sum():5d}"
            f"  {(pred == y_test).mean():.4f}   {t_lin:11.4f}  {lin.score(x_test, y_test):.4f}"
            f"   {t_ny:18.3f}  {t_nyp:7.3f}  {(ny_pred == y_test).mean():.4f}"
        )

    print(
        "\n2. Approximate kernel features against their number, n = 16,000; seconds, best of 3"
    )
    print("   components   Nystroem: fit      acc   random Fourier: fit      acc")
    xt, yt = x[:16_000], y[:16_000]
    for m in (100, 200, 400, 800, 1600):
        t_ny, ny = best_of(partial(approx, "nystroem", m, xt, yt))
        t_rf, rf = best_of(partial(approx, "rff", m, xt, yt))
        print(
            f"   {m:10d}   {t_ny:13.3f}   {ny.score(x_test, y_test):.4f}"
            f"   {t_rf:19.3f}   {rf.score(x_test, y_test):.4f}"
        )
```

Output of the fourth run (about 4 minutes):

```text
1. Time against n: 20 features, 2 classes, 10,000 test points; seconds, best of 3
       n   RBF SVM: fit  predict    SVs     acc   linear: fit     acc   Nystroem 1000: fit  predict     acc
     1000         0.019    0.271    794  0.7580        0.0022  0.6460                0.766    0.433  0.7683
     2000         0.063    0.494   1456  0.7981        0.0028  0.6469                0.931    0.459  0.8025
     4000         0.248    0.863   2544  0.8294        0.0044  0.6477                2.162    0.404  0.8277
     8000         0.920    1.481   4373  0.8483        0.0091  0.6480                3.765    0.376  0.8458
    16000         3.863    2.669   7792  0.8678        0.0266  0.6488               10.026    0.425  0.8532
    32000        17.117    4.880  13746  0.8825        0.0402  0.6507               21.355    0.397  0.8616

2. Approximate kernel features against their number, n = 16,000; seconds, best of 3
   components   Nystroem: fit      acc   random Fourier: fit      acc
          100           0.247   0.7167                 0.214   0.6803
          200           1.528   0.7713                 0.922   0.7084
          400           2.625   0.8255                 2.891   0.7675
          800           8.066   0.8460                 7.003   0.8027
         1600          14.753   0.8630                15.956   0.8328
```

Ranges over the four runs, seconds; accuracy is the same in every run:

| n | Support vectors | Exact: fit | Exact: predict 10,000 | Linear: fit | Nyström: fit | Nyström: predict 10,000 | Accuracy: exact / Nyström / linear |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1,000 | 794 | 0.018–0.019 | 0.271–0.277 | 0.0022–0.0029 | 0.547–0.766 | 0.394–0.451 | 0.758 / 0.768 / 0.646 |
| 2,000 | 1,456 | 0.063–0.067 | 0.482–0.527 | 0.0028–0.0033 | 0.699–1.010 | 0.388–0.459 | 0.798 / 0.803 / 0.647 |
| 4,000 | 2,544 | 0.230–0.248 | 0.845–0.873 | 0.0038–0.0044 | 1.742–2.162 | 0.379–0.404 | 0.829 / 0.828 / 0.648 |
| 8,000 | 4,373 | 0.861–0.920 | 1.438–1.481 | 0.0084–0.0116 | 3.544–3.840 | 0.376–0.413 | 0.848 / 0.846 / 0.648 |
| 16,000 | 7,792 | 3.671–4.717 | 2.617–2.682 | 0.0208–0.0367 | 9.025–10.641 | 0.380–0.427 | 0.868 / 0.853 / 0.649 |
| 32,000 | 13,746 | 15.830–17.292 | 4.668–5.058 | 0.0360–0.0507 | 18.533–22.901 | 0.384–0.429 | 0.883 / 0.862 / 0.651 |

| Components (n = 16,000) | Nyström: fit | Nyström: accuracy | Random Fourier: fit | Random Fourier: accuracy |
| --- | --- | --- | --- | --- |
| 100 | 0.229–0.334 | 0.7167 | 0.165–0.285 | 0.6803 |
| 200 | 0.938–1.528 | 0.7713 | 0.922–1.061 | 0.7084 |
| 400 | 2.625–2.901 | 0.8255 | 2.729–3.426 | 0.7675 |
| 800 | 7.097–8.066 | 0.8460 | 5.880–7.003 | 0.8027 |
| 1,600 | 12.631–15.605 | 0.8630 | 14.871–16.677 | 0.8328 |

![The exact kernel SVM's training time grows about as n²; the approximations grow about as n. fit_times.csv from runs/timings · fastest of the four runs, each the best of 3 calls · one thread](images/4-the-exact-kernel-svm-s-training.png)

*fit\_times.csv from runs/timings · fastest of the four runs, each the best of 3 calls · one thread*

Reading the measurements:

- **Exact training grows about as n².** Each doubling of n multiplies the fit time by about 4: 0.86–0.92 s at 8,000, 3.7–4.7 s at 16,000, 15.8–17.3 s at 32,000. Extrapolated, 100,000 points would take minutes and a million several hours, before the kernel cache stops being enough.
- **Prediction grows with the support vectors,** which grow with n on noisy data: 794 at n = 1,000, 13,746 (43% of the points) at 32,000. Predicting 10,000 points takes 0.27 s at the small end and 4.7–5.1 s at the large one, about half a millisecond per point.
- **Nyström pays a fixed cost and then grows about linearly.** It computes the kernel between every point and 1,000 landmarks and trains a linear SVM on 1,000 dense features: 0.55–0.77 s at n = 1,000, about twice as much per doubling, 18.5–22.9 s at 32,000. On this machine the exact SVM is still slightly faster at 32,000; the lines cross just beyond, and the gap then widens every time n doubles. Its prediction cost does not grow at all: 0.38–0.45 s per 10,000 points at every n, against 4.7–5.1 s for the exact SVM at 32,000.
- **The approximation costs accuracy:** 0.862 against 0.883 at n = 32,000. More components close the gap (0.717 with 100, 0.863 with 1,600 at n = 16,000, against 0.868 exact) and cost time roughly in proportion.
- **Nyström beats random Fourier features at every size,** 0.863 against 0.833 with 1,600 components, at about the same cost. Nyström builds its features from the data, random features from the kernel alone; Yang et al. (NIPS 2012) show that the data-dependent features win clearly when the eigenvalues of the kernel matrix have a large gap.
- **The linear SVM is 300 to 500 times faster and useless here:** 0.65, because 4 clusters per class cannot be split by one hyperplane. Check the linear baseline first all the same: on text it was as good as anything (`text_svm.py`).

### Serving

- **What the model is.** The support vectors, their αᵢyᵢ, b, γ and the scaler. At n = 32,000 that is 13,746 × 20 numbers, about 2.2 MB in f64; with a million rows, 30% of them support vectors and 1,000 features, it would be 2.4 GB. Storing these few arrays in a plain format makes the model portable, as `svm-rs` and linfa-svm reproduce scikit-learn’s predictions from exported files.
- **What one prediction costs.** 13,746 × 20 = 274,920 multiply-adds and 13,746 exponentials, half a millisecond in scikit-learn on this machine and 0.28–0.34 ms in `svm-rs`. Batches go faster as one matrix product K(test, SV) on BLAS; a single request cannot be batched.
- **Cutting latency.** Fewer support vectors (C and γ chosen with an eye on #SV, since the validation curve is often flat near the best), Nyström or random features (fixed cost per prediction), or distilling the SVM into a smaller model. On GPUs, ThunderSVM (Wen et al., 2018) trains and predicts with the libsvm interface.
- **Training on more cores.** scikit-learn’s `SVC` trains each model on one core; a grid search parallelizes across its cells with `n_jobs`. One-vs-one multi-class training is k(k − 1)/2 independent problems, each on its pair of classes only.
- **Privacy.** Support vectors are raw training rows. Deleting a person’s data means retraining if their row was a support vector; this is a reason to prefer a model that stores only weights when the data are personal.
- **Monitoring.** Watch the distribution of decision values and the share of incoming points inside the margin (|f(x)| < 1): a rising share means the data have moved toward the boundary, before labels arrive to show it as error.

## [L5] Architecture and trade-offs

Whether an SVM belongs in a product is decided less by accuracy, where it is often competitive, than by four system questions: how big the data is and what kind, what the output is used for, what the model costs to serve, and how it is updated or made to forget.

### Where kernel methods fit

|  | Linear SVM | Kernel SVM | Kernel features + linear model | Gradient-boosted trees (12.9) | Neural network |
| --- | --- | --- | --- | --- | --- |
| Sweet spot | Millions of sparse rows | Up to tens of thousands of rows | Hundreds of thousands to millions | Any size of table | Large, raw data |
| Features | Many, sparse (text, hashed) | Dense, tens to hundreds, comparable scales | As for kernel SVM | Mixed types, missing values, no scaling needed | Images, text, audio, sequences |
| Training | One pass per epoch over the non-zeros | Between n² and n³ kernel evaluations | n × m features, then linear | Fast, parallel | Accelerators |
| One prediction | One sparse dot product | One kernel value per support vector | m features, one dot product | One path per tree | One forward pass |
| Scores as probabilities | After calibration | After calibration | After calibration | Roughly, better after calibration | Roughly, better after calibration |
| Tuning | C | C, γ, scaling | C, γ, m | Many knobs | Architecture and training |

Two cells deserve a second look. A kernel SVM’s training cost grows faster than its data, which caps it, and the scale layer measures where. And a kernel SVM’s prediction cost is proportional to its number of support vectors, which grows with n on noisy data, because every point inside the street becomes one.

### A kernel model contains its training data

An RBF SVM is stored as its support vectors, raw training examples, together with αᵢyᵢ, b, γ and the scaler. Three consequences follow:

- **Privacy.** Shipping the model ships part of the training set, verbatim. If the data are personal, the model is personal data (3.9, 10.12), and anyone who can read the model file can read those rows. A linear model, or a kernel model approximated by random features, keeps weights instead of examples.
- **Forgetting.** A request to delete one person’s data is free to honour when their row is not a support vector: the leave-one-out proof shows the model would not change. When it is one, the model must be retrained, though the old α make a good starting point.
- **Everything that shaped the distances ships with it.** The scaler, γ and the feature pipeline are part of the model. Serving standardized training rows against unscaled requests does not fail loudly; it quietly turns the wine model of the practice layer from 0.983 into 0.657 accuracy.

### Serving cost

A prediction is Σ over support vectors of αᵢyᵢk(xᵢ, x): one kernel value, so one p-term distance and one exponential, per support vector. Batches should be computed as a matrix product of the queries with the support vectors, the lesson of 12.6. When latency is too high there are three levers, in order of effort: fewer support vectors (smaller C or γ if validation allows), a kernel approximation with m features (prediction then costs about m × p), or distilling the SVM into a cheaper model trained on its outputs.

### Scores, probabilities and decisions

An SVM’s decision value is a signed, scaled distance from the boundary, and the theory layer showed why it is not a probability: the hinge loss is minimized by the sign of 2η − 1, not by η. For ranking (AUC, top-k) the raw value is enough. For decisions with costs, thresholds or downstream arithmetic, calibrate on held-out data with `CalibratedClassifierCV(..., ensemble=False)`, sigmoid (Platt, 1999) or isotonic (12.4). For more than two classes `SVC` trains one-vs-one, n\_classes(n\_classes − 1)/2 binary models, and pairwise coupling (Wu, Lin and Weng, 2004) turns their outputs into class probabilities.

### Relatives worth knowing

- **Support vector regression** fits a tube of half-width ε around the data and ignores errors inside it, so it is robust to small noise and sparse in α (`SVR`).
- **One-class SVM** separates the data from the origin in feature space to describe where normal data live, for novelty detection (Schölkopf et al., 2001; 12.15).
- **Kernel ridge regression and Gaussian processes** fit the same RKHS functions with a squared loss; a Gaussian process (12.12) adds a posterior variance, a calibrated error bar that an SVM does not have.
- **Kernel PCA** (12.11) applies the kernel trick to principal components.

### Choosing

| Situation | Start with | Because |
| --- | --- | --- |
| Text or other sparse, high-dimensional data | Linear SVM or logistic regression | Linear is usually enough when p is large; training is cheap |
| A few thousand rows of dense measurements | RBF SVM, C and γ by grid search | Accurate with two knobs; training takes seconds |
| Hundreds of thousands of rows, kernel-like structure | Nyström or random features with a linear SVM | Exact training is too slow; the approximation is close |
| Heterogeneous business tables | Gradient-boosted trees (12.9) | No scaling, handles missing values and mixed types |
| Probabilities drive the decision | Logistic regression, or a calibrated SVM | SVM scores are not probabilities |
| The model may not contain raw training rows | Linear model or explicit random features | Kernel SVMs store support vectors verbatim |
| Very little labelled data, a good similarity | Kernel SVM or a Gaussian process | Kernels encode prior knowledge of similarity directly |

### When the theory matters in production

The number of support vectors is a free diagnostic. The leave-one-out bound says the error is at most #SV/n, and in practice a model where most training points are support vectors is either facing heavily overlapping classes or overfitting with a γ too large. In `theory.py`, the setting that made 434 of 569 points support vectors had nearly four times the error of the ones with 52 to 111. Monitor the fraction after every retraining; a jump is an early warning that the data or the labels changed.

## [L6] Frontier

Kernel methods lost the benchmarks to deep learning in the 2010s and became, in the same decade, one of the main tools for understanding it. They keep returning in new forms.

### The neural tangent kernel

Jacot, Gabriel and Hongler (2018) showed that as the width of a network goes to infinity, under a suitable scaling of its parameters, training it by gradient descent becomes kernel regression with a fixed kernel, the *neural tangent kernel* Θ(x, x′) = ∇θf(x)·∇θf(x′), taken at initialization. Everything in this chapter then applies to infinitely wide networks: convergence, the representer form of the solution, RKHS norms as complexity. Arora et al. (2019) computed the kernel of convolutional networks exactly and found that on CIFAR-10 it beat earlier kernel methods by 10 percentage points but stayed 6 points below the corresponding finite network. The gap is the point: in the kernel regime the features do not change during training, and real networks learn features. 13.11 takes this up.

### Kernel machines that learn features

Radhakrishnan, Beaglehole, Pandit and Belkin (2024) traced feature learning in neural networks to the *average gradient outer product* of the trained model and built Recursive Feature Machines around it: kernel machines that alternate fitting with re-weighting the input space by that product, so the kernel adapts to the task. They report that these models capture the features deep fully connected networks learn and do well on tabular benchmarks. Whether such backpropagation-free feature learning extends to images and text is open.

### Kernel methods at scale

The n² memory and n²–n³ time of exact methods are not the end. FALKON (Rudi, Carratino and Rosasco, 2017) combines Nyström centres, preconditioning and conjugate gradients and reaches optimal statistical accuracy with essentially O(n) memory and O(n√n) time, on millions of points on one machine. EigenPro 3 (Abedsoltan, Belkin and Pandit, 2023) decouples the number of centres from the number of training points, so model size and data size can grow independently, as they do for neural networks, and trains on several GPUs.

### Attention as a kernel smoother

Softmax attention for one query q is Σⱼ k(q, kⱼ)vⱼ / Σⱼ k(q, kⱼ) with k(q, k) = exp(q·k/√d): a kernel smoother over the keys (Tsai et al., 2019). exp of a dot product is a valid kernel by derivation 6. Replacing it by an explicit random-feature map φ with φ(q)·φ(k) ≈ k(q, k) lets the sums be reordered, which makes attention linear rather than quadratic in sequence length: the idea behind Performers (Choromanski et al., 2021), a direct descendant of the random Fourier features of the scale layer. Part XIV returns to efficient attention.

### Interpolation and benign overfitting

Belkin, Ma and Mandal (2018) showed that kernel machines which interpolate noisy training labels, with zero training error, can still generalize well, exactly the behaviour that puzzled people in deep networks, and that norm-based bounds like those of the theory layer cannot explain it. Their conclusion, that understanding deep learning needs understanding kernel learning first, set off the line of work on benign overfitting and double descent that 12.5 introduced.

### Open questions

- Can kernel machines with learned features close the gap to deep networks on images and text, or is depth itself essential?
- Which properties of a high-dimensional data distribution make interpolating kernel machines generalize, and can they be checked on a given data set?
- How should kernels be designed for graphs, sequences and sets now that learned embeddings exist, and is a kernel on top of a learned embedding ever better than a linear head?
- What do exact unlearning and privacy guarantees cost for models that store training points, and can kernel approximations give both accuracy and a guarantee?

## Summary

### Key results

- An SVM picks the separating hyperplane with the widest margin. The soft margin trades width against hinge losses, and C sets the price of a violation.
- The dual uses the data only through dot products, so a kernel k(x, z) = φ(x)·φ(z) gives a linear model in a feature space that is never built. The solution f(x) = Σαᵢyᵢk(xᵢ, x) + b depends only on the support vectors.
- The KKT conditions sort the points: αᵢ = 0 outside the margin, 0 < αᵢ < C exactly on it, αᵢ = C inside it or misclassified.
- A function is a kernel exactly when all its Gram matrices are positive semidefinite. Each kernel has one RKHS, and the representer theorem puts every regularized solution in the span of the training points.
- SMO solves the dual two variables at a time in closed form; libsvm adds second-order working-set selection, a kernel cache and shrinking. For linear models, dual coordinate descent (liblinear) is linear in the data.
- In practice: standardize inside the pipeline, search C and γ on a log grid, calibrate on held-out data for probabilities, and try a linear model first on text.
- Theory: the bounds do not depend on the dimension of the feature space. The leave-one-out error is at most #SV/n, margin bounds depend on ‖f‖ and k(x, x), and the hinge loss is classification-calibrated.
- At scale, the kernel matrix costs n² memory and training between n² and n³ time, and prediction costs one kernel evaluation per support vector. Nyström and random features turn the problem back into a linear one.
- At the frontier, the neural tangent kernel links wide networks to kernel regression, kernel solvers on GPUs reach millions of points, and attention can be read as a kernel smoother.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Hard-margin example | w = (1, 0), b = −2, width 2, dual = primal = 1/2 | `worked_example.py` |
| Breast cancer, RBF SVM (γ = 1/30, C = 1) | 96 support vectors, 45 at C, test accuracy 0.9532 | `svm_smo.py` |
| SMO from scratch against libsvm | 156 against 164 iterations, objective −42.768065 against −42.768062, 171/171 predictions agree | `svm_smo.py` |
| Rust SMO | 156 iterations, the same as the Python version | `svm-rs` |
| Dual coordinate descent against LinearSVC | objective 14.222027 against 14.222026 | `linear_svm.py` |
| Scaling on wine | accuracy 0.657 raw, 0.983 standardized | `practice.py` |
| Movie reviews, 5-fold CV | linear SVM 0.855, RBF 0.848, logistic regression 0.859, naive Bayes 0.817 | `text_svm.py` |
| Random labels | RBF SVM: 100% training accuracy, 63% cross-validated | `theory.py` |
| Polynomial degree 3 on 784 pixels | 80,931,145 features behind one kernel | `kernels.py` |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Hard-margin primal | min ½‖w‖² subject to yᵢ(w·xᵢ + b) ≥ 1 |
| Soft-margin primal | min ½‖w‖² + C Σ max(0, 1 − yᵢ(w·xᵢ + b)) |
| Dual | max Σαᵢ − ½ ΣΣ αᵢαⱼyᵢyⱼk(xᵢ, xⱼ), subject to 0 ≤ αᵢ ≤ C and Σαᵢyᵢ = 0 |
| Weights and decision function | w = Σαᵢyᵢφ(xᵢ), f(x) = Σαᵢyᵢk(xᵢ, x) + b |
| Margin width | 2/‖w‖ |
| Kernels | linear x·z; polynomial (γx·z + r)^d; RBF exp(−γ‖x − z‖²) |
| scikit-learn default γ | gamma = “scale” = 1/(p·Var(X)) |
| Representer theorem | f\* = Σαᵢk(·, xᵢ) |
| Kernel ridge regression | α = (K + λI)⁻¹y |
| SMO step | t\* = −(yᵢGᵢ − yⱼGⱼ)/aᵢⱼ, aᵢⱼ = Kᵢᵢ + Kⱼⱼ − 2Kᵢⱼ, then clip to the box |
| Stopping rule | m(α) − M(α) < tol (largest KKT violation) |
| Leave-one-out bound | LOO error ≤ #SV/n |
| Margin bound (probability 1 − δ) | error ≤ share of margins < 1 + 2B√(Σk(xᵢ, xᵢ))/n + 3√(log(2/δ)/2n) |
| Random Fourier features | z(x) = √(2/m)·cos(Ωx + b), Ω \~ N(0, 2γI), b \~ U\[0, 2π\] |
| Nyström | K ≈ KₙₘKₘₘ⁺ Kₘₙ |

### Glossary

| Term | Meaning |
| --- | --- |
| Margin | Distance from the boundary to the nearest training points; the street has width 2/‖w‖ |
| Support vector | Training point with αᵢ > 0: on the margin, inside it or misclassified |
| Hinge loss | max(0, 1 − yf(x)), zero once a point is beyond the margin |
| Slack ξᵢ | How far point i falls short of margin 1; equals its hinge loss at the optimum |
| C | Price of slack; large C means fewer violations and a narrower margin |
| γ | Inverse width of the RBF kernel; large γ means each support vector reaches less far |
| Kernel | k(x, z) = ⟨φ(x), φ(z)⟩ for some feature map φ |
| Gram matrix | The matrix Kᵢⱼ = k(xᵢ, xⱼ) |
| RKHS | The Hilbert space of functions a kernel defines, with f(x) = ⟨f, k(·, x)⟩ |
| SMO | Sequential minimal optimization: update two dual variables at a time |
| Working set | The pair of variables SMO updates in one iteration |
| Shrinking | Temporarily dropping variables that are likely to stay at a bound |
| Kernel cache | Memory holding recently used columns of K |
| Platt scaling | A sigmoid fitted to decision values to get probabilities |
| Nyström method | Low-rank approximation of K from m landmark columns |
| Random Fourier features | Random cosine features whose dot product approximates a shift-invariant kernel |
| One-vs-one | Multi-class by one binary SVM per pair of classes, as in SVC |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| A few thousand dense, standardized rows | RBF SVC; search C and γ on log grids with cross-validation |
| Text or other sparse, high-dimensional data | LinearSVC or logistic regression on tf-idf |
| Probabilities needed | `CalibratedClassifierCV(SVC(), ensemble=False)`, not `probability=True` |
| Imbalanced classes | `class_weight="balanced"`, then choose a threshold on the decision value |
| More than about 50,000 rows | Nyström or random features with a linear model, or a GPU solver |
| Training accuracy 100%, validation poor | Lower γ, then C; check the support-vector share |
| Many classes | SVC trains k(k − 1)/2 models; LinearSVC trains k |
| Tight prediction latency | Fewer support vectors, an approximate kernel, or a different model |
| A custom similarity for strings or graphs | A kernel built from it, after checking it is positive semidefinite |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. Why does deleting a training point that is not a support vector leave an SVM unchanged, while deleting any point changes a logistic regression?
2. An RBF SVM scores 100% on its training data and 64% in cross-validation. Which two parameters would you change first, in which direction, and what would you check before touching either?
3. Explain why an RBF SVM needs standardized features and a decision tree does not.

**L2: computing**

4. Two points: (0, 0) labelled −1 and (2, 2) labelled +1. Find the hard-margin w and b, the width of the street, and the dual α, by hand.
5. Compute (x·z + 1)² for x = (1, 2) and z = (3, −1) directly, then as φ(x)·φ(z) with the six features of `kernels.py`.
6. With the C = 1 solution of the worked example, w = (0.846, 0.269) and b = −1.269, compute the hinge losses of the positive (1.5, 0.5) and (3, 1) and the negative (1, 0). Which of the three are support vectors?

**L3: deriving**

7. Derive the dual of the hard-margin SVM, without slack variables, and show that ‖w‖² = Σαᵢ at the optimum.
8. Show that the SMO direction d = yᵢeᵢ − yⱼeⱼ keeps Σαₜyₜ fixed, derive the unclipped step t\*, and show that aᵢⱼ = ‖φ(xᵢ) − φ(xⱼ)‖².
9. Show that k(x, z) = min(x, z) on \[0, ∞) is a kernel. Hint: min(x, z) = ∫₀^∞ 1\[t ≤ x\]·1\[t ≤ z\] dt.

**L4: proving**

10. Prove that the empirical Rademacher complexity of the RKHS ball of radius B is at most (B/n)√(Σk(xᵢ, xᵢ)), and evaluate the margin-bound term 2B/√n for the RBF kernel with B = 7.47 and n = 569.
11. Show that the hinge loss is classification-calibrated: for fixed η, minimize η·max(0, 1 − f) + (1 − η)·max(0, 1 + f) over f. Evaluate for η = 0.7.
12. For the RBF kernel, show that k(x, x) = 1 and ‖φ(x) − φ(z)‖² = 2 − 2k(x, z). Conclude that every point lies on the unit sphere of the RKHS and that SMO’s aᵢⱼ never exceeds 2. Evaluate for distance 1 and γ = 0.5.

**L5: designing**

13. A mail provider has 50 million labelled emails with 2 million sparse features and retrains every night. Kernel SVM, linear SVM, or random features with a linear model? Start from the size of the kernel matrix.
14. An insurer must explain to an auditor why a claim was flagged. What can an RBF SVM, a linear SVM and gradient-boosted trees each show, and which would you choose?
15. An RBF SVM trained on 32,000 points has 13,746 support vectors in 20 dimensions and must answer one request in under 0.1 ms on one core. Estimate the work per prediction and give three ways to meet the budget.

**L6: researching**

16. Explain what the neural tangent kernel is and why training an infinitely wide network by gradient descent is kernel regression. What does the kernel regime fail to capture?
17. Show that 2·E\[cos(ω·x + b)·cos(ω·z + b)\] = exp(−‖x − z‖²/2) for ω \~ N(0, I) and b \~ U\[0, 2π\]. How fast does the average over m random features converge?
18. Softmax attention is a kernel smoother with k(q, k) = exp(q·k/√d). Is that a positive semidefinite kernel? What does a linear-attention model replace it with, and what does it give up?

### Answer sketches

**1.** A point with αᵢ = 0 does not appear in w = Σαᵢyᵢxᵢ, and the leave-one-out proof shows the remaining solution stays optimal without it. The logistic loss is positive everywhere, so every point contributes to the gradient (in `linear_svm.py`, from 8.4 × 10⁻²² up), and removing any of them moves the optimum, if only slightly.

**2.** γ first, downwards: a large γ makes every point its own island; then C, downwards. Before either, check that the features are standardized inside the cross-validation pipeline and that no test rows leaked into training. The fraction of support vectors is a quick diagnostic: near 1 means memorization (`theory.py`: 434 of 569 at γ = 0.3).

**3.** The RBF kernel depends on Euclidean distances, so the feature with the largest scale dominates them (breast cancer: standard deviations differing by a factor of 215,171, accuracy 0.921 raw against 0.977 standardized in `practice.py`). A tree splits on one feature at a time, and a threshold on a rescaled feature is just a rescaled threshold.

**4.** The street is perpendicular to the segment between the points, through its midpoint (1, 1): w = (a, a) with f(2, 2) = 4a + b = 1 and f(0, 0) = b = −1, so a = 1/2, w = (1/2, 1/2), b = −1. Width 2/‖w‖ = 2√2 = 2.8284, the distance between the points. From w = α₊(2, 2) and Σαᵢyᵢ = 0: α = 1/4 for both, and Σαᵢ = 1/2 = ‖w‖².

**5.** x·z = 3 − 2 = 1, so (1 + 1)² = 4. φ(x) = (1, √2, 2√2, 1, 4, 2√2) and φ(z) = (1, 3√2, −√2, 9, 1, −3√2) give 1 + 6 − 4 + 9 + 4 − 12 = 4.

**6.** f(1.5, 0.5) = 0.1345, hinge 0.8655; f(3, 1) = 1.538, hinge 0; f(1, 0) = −0.423, and with y = −1 the hinge is 1 − 0.423 = 0.577. The first and third have margin below 1 and are support vectors; (3, 1) is not. (These use the rounded coefficients.)

**9.** Take φ(x) to be the function t ↦ 1\[t ≤ x\] in L²\[0, ∞). Then ⟨φ(x), φ(z)⟩ = ∫1\[t ≤ x\]1\[t ≤ z\]dt = min(x, z), so every Gram matrix is a Gram matrix of vectors and is positive semidefinite. min(x, z) is the covariance of Brownian motion.

**10.** sup over ‖f‖ ≤ B of ⟨f, Σσᵢφ(xᵢ)⟩ is B‖Σσᵢφ(xᵢ)‖, and E‖·‖ ≤ √(E‖·‖²) = √(Σk(xᵢ, xᵢ)) because Eσᵢσⱼ = 0 for i ≠ j. For the RBF kernel that gives B/√n = 7.47/√569 = 0.3132, so 2B/√n = 0.6263 (`theory.py` prints 0.6259 with the unrounded B).

**11.** For η > 1/2 the risk is piecewise linear with slopes −η + (1 − η) < 0 on \[−1, 1\] and positive beyond 1, so the minimum is at f = 1 with value 2(1 − η); symmetrically f = −1 for η < 1/2. The minimizer is sign(2η − 1), the Bayes decision. For η = 0.7: minimum 0.6 at f = 1.

**12.** k(x, x) = exp(0) = 1 = ‖φ(x)‖². ‖φ(x) − φ(z)‖² = k(x, x) + k(z, z) − 2k(x, z) = 2 − 2k(x, z) ≤ 2, since k > 0. At distance 1 with γ = 0.5: 2 − 2e⁻⁰·⁵ = 0.7869.

**13.** (5 × 10⁷)² entries × 8 bytes = 20 petabytes: no exact kernel method. Random features would turn each sparse email into m dense numbers and lose the sparsity that makes text cheap. A linear SVM or logistic regression on hashed sparse features trains in time proportional to the non-zeros, and on text it is usually as accurate (`text_svm.py`: linear 0.855 against RBF 0.848).

**14.** A linear SVM shows one weight per feature, so each feature’s contribution wⱼxⱼ to this claim’s score. An RBF SVM can show the most similar support vectors and their weights, but similarity in an implicit feature space is hard to audit. Trees show paths and per-feature attributions (12.9). Choose the linear model or trees unless the RBF SVM is clearly more accurate, and then document why.

**15.** 13,746 × 20 = 274,920 multiply-adds and 13,746 exponentials, a few hundred microseconds on one core. Options: fewer support vectors (smaller C or γ, if validation allows), a 1000-feature Nyström or random-feature approximation (21,000 multiply-adds and 1000 cosines), or distilling the SVM into a smaller model; batching requests helps throughput, not single-request latency.

**17.** 2cos A cos B = cos(A − B) + cos(A + B), and averaging over b kills the second term, leaving E cos(ω·(x − z)), which is the characteristic function of N(0, I), exp(−‖x − z‖²/2). The error of the average over m features shrinks like 1/√m: at distance 1 (exact 0.6065), `exercises_check.py` gets 0.6597 with 100 features, 0.5962 with 10,000 and 0.6081 with 1,000,000.

### Unsolved exercises

Exercises 7, 8, 16 and 18 have no sketch: 7 and 8 follow derivations 2 and 4, and 16 and 18 are open.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What is a support vector, and why does the SVM depend only on support vectors?** The points on or inside the margin. The hinge loss is zero beyond margin 1, so the other points get αᵢ = 0 and drop out of w = Σαᵢyᵢxᵢ; moving or deleting them changes nothing.

**What do C and γ control?** C is the price of margin violations, the inverse of regularization strength; γ is how far one support vector’s influence reaches. Both large means a wiggly boundary that can memorize. Tune them together on a logarithmic grid with cross-validation.

**Why scale features before an RBF SVM?** The kernel is a function of Euclidean distance, so the feature with the largest numbers decides it. Fit the scaler inside the cross-validation pipeline.

### L3: mid-level

**Explain the kernel trick with an example.** The dual and the prediction use the data only through dot products, so replacing x·z by k(x, z) = φ(x)·φ(z) trains a linear model on φ(x) without computing φ. Example: (x·z + 1)² in two dimensions is the dot product of six features; degree 3 on 784 pixels stands for 81 million.

**Hinge loss or logistic loss: when does the difference matter?** Both are convex upper bounds on the 0-1 loss and grow linearly for badly misclassified points. The hinge is exactly zero beyond margin 1, which gives sparse solutions and support vectors; the logistic loss gives every point a weight and yields probabilities. Accuracy is usually close; serving, sparsity and probability needs decide.

**How do you get probabilities from an SVM?** Calibrate the decision value on held-out data, Platt’s sigmoid or isotonic, with `CalibratedClassifierCV(..., ensemble=False)`; `SVC(probability=True)` is deprecated and leaves `predict` and `predict_proba` able to disagree. For several classes, couple the pairwise probabilities.

**LinearSVC or SVC(kernel="linear")?** Different solvers for nearly the same problem: liblinear’s dual coordinate descent, linear in the data and fine for millions of sparse rows, against libsvm’s SMO with a kernel matrix. LinearSVC also penalizes the intercept, uses the squared hinge by default, and does one-vs-rest rather than one-vs-one.

### L4: senior

**State the representer theorem and its consequences.** Any minimizer of a loss on the training values plus an increasing function of the RKHS norm is Σαᵢk(·, xᵢ). So the problem has n unknowns whatever the feature space, training needs the n × n kernel, and prediction needs the stored points.

**How can an SVM with an infinite-dimensional feature space generalize?** Its guarantees do not depend on the dimension: margin bounds depend on ‖f‖ and k(x, x), the leave-one-out bound on #SV/n. Without regularization the same kernel memorizes random labels, so the control comes from C and γ.

**Walk through one SMO iteration.** Pick i as the maximal KKT violator in I\_up and j by the largest second-order decrease; solve the two-variable problem along yᵢeᵢ − yⱼeⱼ in closed form, step −(yᵢGᵢ − yⱼGⱼ)/aᵢⱼ; clip to the box; update the gradient with two kernel rows; stop when m(α) − M(α) < tol. Mention the kernel cache and shrinking.

**What makes a function a valid kernel, and how do you check one?** Every Gram matrix must be symmetric positive semidefinite. Build kernels from valid ones with sums, products, positive scaling and exp; test a candidate by the smallest eigenvalue of Gram matrices on real data. The sigmoid kernel fails.

### L5: staff and principal

**An RBF SVM wins on a 50,000-row sample but you have 2 million rows. What do you build?** Not an exact SVM: between n² and n³ work and n² memory. Nyström or random features with a linear model, validated against the exact SVM on the sample, or a solver built for scale (FALKON, GPU solvers); and compare with gradient-boosted trees before committing.

**A privacy review flags your deployed SVM. Why, and what do you change?** Its support vectors are raw training rows stored in the model file. Move to a model that stores weights (linear, random features, trees), or treat the model file as personal data with access control, retention and a deletion procedure, retraining when a deleted row was a support vector.

**When would you still choose an SVM today?** For a few thousand dense rows where it is accurate with two knobs; as a strong linear baseline on text; when a good similarity exists for structured objects (strings, graphs) that a kernel can encode; and for novelty detection with a one-class SVM.

## Further reading

One recommendation per need, then everything else this chapter cites.

| Source | Why read it | Level |
| --- | --- | --- |
| Hsu, Chang and Lin, “A practical guide to support vector classification”, National Taiwan University (csie.ntu.edu.tw/\~cjlin/papers/guide/guide.pdf) | Scaling, the C–γ grid and the workflow, in a few pages | L2 |
| Cortes and Vapnik, “Support-vector networks”, Machine Learning 20(3):273–297, 1995 | The soft margin, in the paper that introduced it | L3 |
| Boser, Guyon and Vapnik, “A training algorithm for optimal margin classifiers”, COLT 1992, pp. 144–152 | The first SVM: maximum margin with kernels | L3 |
| Platt, “Sequential minimal optimization: a fast algorithm for training support vector machines”, Microsoft Research MSR-TR-98-14, 1998 | SMO in its original, readable form | L3 |
| Chang and Lin, “LIBSVM: a library for support vector machines”, ACM Transactions on Intelligent Systems and Technology 2(3):27, 2011 | The implementation behind SVC: shrinking, caching, probabilities | L3 |
| Hsieh, Chang, Lin, Keerthi and Sundararajan, “A dual coordinate descent method for large-scale linear SVM”, ICML 2008, pp. 408–415 | The algorithm behind liblinear and LinearSVC | L3 |
| Fan, Chen and Lin, “Working set selection using second order information for training support vector machines”, JMLR 6:1889–1918, 2005 | The working-set rule in libsvm and in this chapter’s code | L4 |
| Schölkopf and Smola, *Learning with Kernels*, MIT Press, 2002 | Kernels, RKHS and the whole family of SVM variants | L4 |
| Steinwart and Christmann, *Support Vector Machines*, Springer, 2008 | Consistency, rates and universal kernels with full proofs | L4 |
| Mohri, Rostamizadeh and Talwalkar, *Foundations of Machine Learning*, 2nd ed., MIT Press, 2018, chapters 5 and 6 | Margin bounds and kernel methods with proofs | L4 |
| Rahimi and Recht, “Random features for large-scale kernel machines”, NIPS 20, 2007 | Random Fourier features, short and influential | L4 |
| scikit-learn user guide, sections 1.3 Kernel ridge regression, 1.4 Support Vector Machines and 6.7 Kernel Approximation (scikit-learn.org) | The parameters, solvers and their defaults | L2 |

Also cited: Aronszajn, “Theory of reproducing kernels”, Transactions of the AMS 68(3):337–404, 1950; Mercer, Philosophical Transactions of the Royal Society A 209:415–446, 1909; Kimeldorf and Wahba, Journal of Mathematical Analysis and Applications 33(1):82–95, 1971; Schölkopf, Herbrich and Smola, “A generalized representer theorem”, COLT 2001, LNCS 2111:416–426; Bartlett and Mendelson, JMLR 3:463–482, 2002; Zhang, Annals of Statistics 32(1):56–85, 2004; Bartlett, Jordan and McAuliffe, JASA 101(473):138–156, 2006; Steinwart, JMLR 2:67–93, 2001, and IEEE Transactions on Information Theory 51(1):128–142, 2005; Platt, “Probabilistic outputs for support vector machines”, in *Advances in Large Margin Classifiers*, MIT Press, 1999, pp. 61–74; Wu, Lin and Weng, JMLR 5:975–1005, 2004; Schölkopf et al., “Estimating the support of a high-dimensional distribution”, Neural Computation 13(7):1443–1471, 2001; Joachims, “Text categorization with support vector machines”, ECML 1998, LNCS 1398:137–142; Williams and Seeger, “Using the Nyström method to speed up kernel machines”, NIPS 13, 2001, pp. 682–688; Yang, Li, Mahdavi, Jin and Zhou, “Nyström method vs random Fourier features: a theoretical and empirical comparison”, NIPS 25, 2012, pp. 476–484; Wen et al., “ThunderSVM”, JMLR 19(21):1–5, 2018; Jacot, Gabriel and Hongler, “Neural tangent kernel”, NeurIPS 31, 2018; Arora et al., “On exact computation with an infinitely wide neural net”, NeurIPS 32, 2019; Radhakrishnan, Beaglehole, Pandit and Belkin, Science 383(6690):1461–1467, 2024; Rudi, Carratino and Rosasco, “FALKON”, NIPS 30, 2017, pp. 3888–3898; Abedsoltan, Belkin and Pandit, “Toward large kernel models”, ICML 2023, PMLR 202:61–78; Tsai et al., “Transformer dissection”, EMNLP-IJCNLP 2019, pp. 4344–4353; Choromanski et al., “Rethinking attention with Performers”, ICLR 2021; Belkin, Ma and Mandal, “To understand deep learning we need to understand kernel learning”, ICML 2018, PMLR 80:541–549; Pang and Lee, ACL 2004.

**Companion code.** Every listing in this chapter is in the [code bundle](code/): the `python/` folder and two Rust crates, `svm-rs`, dependency-free, and `svm-ext`, which checks linfa-svm against it and against scikit-learn. The README gives the run order, versions and machine.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) · [12.8 Decision trees →](../08-decision-trees/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
