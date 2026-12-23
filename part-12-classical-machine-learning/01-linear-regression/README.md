# 12.1 Linear Regression

[Contents](../../README.md) · [Part XII](../README.md) · [12.2 Regularization →](../02-regularization/README.md) · [Code](code/)

Linear regression predicts a number as a weighted sum of input features, choosing the weights that make the squared prediction errors as small as possible. It is the simplest learning algorithm, the foundation that most of machine learning builds on, and still a workhorse in production.

## Level map

Read up to your level and stop there. The L1 layer needs no background at all; each deeper layer adds the prerequisites listed below.

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea | Explain what linear regression does, and when it makes sense, in plain words |
| L2 | + Formal setup, worked example, Python | Fit, evaluate and interpret a model with NumPy and scikit-learn |
| L3 | + Derivations, in practice, Rust | Derive the solution three ways, diagnose a bad fit, implement it in two languages |
| L4 | + Theory and proofs, at scale and in production | Prove its guarantees, quantify uncertainty, fit it on billions of rows |
| L5 | + Architecture and trade-offs | Decide where linear models belong in a system, and defend the choice |
| L6 | + Frontier | Connect it to double descent, implicit bias, and how transformers learn in context |

**Prerequisites by layer**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.2 Vectors and matrices](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) | Formal setup, Python | L2 |
| [2.3 NumPy and vectorization](../../part-02-programming-and-tools/03-numpy-and-vectorization.md) | Python | L2 |
| [1.4 Calculus](../../part-01-mathematical-foundations/04-calculus.md) and [1.5 Matrix calculus](../../part-01-mathematical-foundations/05-matrix-calculus.md) | Derivations | L3 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) (projections, SVD) | Geometric view, numerical solvers | L3 |
| [1.9 Optimization](../../part-01-mathematical-foundations/09-optimization.md) | Gradient descent | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) and [1.8 Statistics](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Probabilistic view, theory and proofs | L3–L4 |

## [L1] The big idea

Linear regression draws the straight line that runs as close as possible to a cloud of data points, then uses that line to make predictions. Suppose a teacher records how many hours five students studied and what each scored on a test. Each student is a dot; the line through them predicts the score for any number of hours.

![Each extra hour of study adds about 0.6 points to the score. Illustrative data: five students, hours studied vs test score](images/1-each-extra-hour-of-study-adds.png)

*Illustrative data: five students, hours studied vs test score*

**What "as close as possible" means.** No straight line passes through every dot, so each dot misses the line by some vertical distance, called its *residual*. Linear regression squares each miss and adds them up, then picks the line that makes this total smallest. That is why the method is also called *least squares*. Squaring does two jobs: misses above and below the line cannot cancel out, and a big miss counts far more than a small one.

**An analogy.** Picture a rigid rod, with each dot tied to it by a vertical spring. Let go, and the rod settles where the springs' total stored energy is lowest. A spring's energy grows with the square of its stretch, so the resting rod is exactly the least-squares line.

**What the line tells you.** The *slope* (0.6) is how much the prediction rises per extra unit of input: 0.6 points per hour. The *intercept* (2.2) is the prediction when the input is zero. With several inputs, such as a house's size, age and distance to the city center, each input gets its own weight; the line becomes a flat surface in more dimensions, but the idea is the same.

**"Linear" is less limiting than it sounds.** The prediction must be a weighted sum of inputs, but the inputs can be anything you compute: hours squared, the logarithm of income, or a yes/no flag. That lets a linear model follow curves.

**When it fits, and when it does not.** It works well when the relationship is roughly straight, when you need to explain the prediction, when data is limited, or as a quick first model to beat. It struggles when effects are strongly curved or interact in complex ways, when there are many extreme outliers, and when the answer is a category rather than a number (that is logistic regression, chapter [12.3](../03-logistic-regression-and-glms/README.md)).

**Where it is used:**

- **Pricing and valuation:** estimating a house's price from its size, age and location.
- **Forecasting:** a baseline for next month's demand or sales.
- **Science, medicine and economics:** measuring how strongly one quantity moves with another, such as a dose and its effect.
- **Product experiments:** sharpening the results of A/B tests by adjusting for how users behaved before the test.
- **Engineering:** calibrating sensors so their readings match true values.
- **Inside neural networks:** the final layer of most networks is a linear regression (or its classification cousin) on top of learned features.

**One warning that applies at every level:** a line shows that two things move together, not that one causes the other. Students who study more may also be more motivated, and motivation could be what raises the score. Chapter [12.16](../16-causal-inference/README.md) covers how to reason about cause.

## [L2] Formal setup

We have n examples, each with d numeric input features and one numeric target. The model predicts the target as a weighted sum of the features plus a constant, and training chooses the weights that minimize the mean squared error.

**Data.** Pairs (xᵢ, yᵢ) for i = 1, …, n, where xᵢ is a vector of d features and yᵢ is a real number.

**Model.** Prepending a constant 1 to each feature vector lets the intercept w₀ be treated like any other weight:

```math
\hat{y}_i = w_0 + w_1 x_{i1} + \dots + w_d x_{id} = \mathbf{w}^\top \tilde{\mathbf{x}}_i, \qquad \tilde{\mathbf{x}}_i = (1, x_{i1}, \dots, x_{id})
```

Stacking all n examples as rows gives the *design matrix* X, whose first column is all ones, and the predictions for every example at once:

```math
X = \begin{bmatrix} 1 & x_{11} & \cdots & x_{1d} \\ \vdots & \vdots & & \vdots \\ 1 & x_{n1} & \cdots & x_{nd} \end{bmatrix}, \qquad \hat{\mathbf{y}} = X\mathbf{w}
```

**Loss.** The mean squared error (MSE) over the training set:

```math
L(\mathbf{w}) = \frac{1}{n}\sum_{i=1}^{n} (y_i - \hat{y}_i)^2 = \frac{1}{n}\lVert \mathbf{y} - X\mathbf{w} \rVert^2
```

**Solution.** The weights that minimize L satisfy the *normal equations* (derived three ways in the L3 layer):

```math
X^\top X\,\hat{\mathbf{w}} = X^\top \mathbf{y} \quad\Longrightarrow\quad \hat{\mathbf{w}} = (X^\top X)^{-1} X^\top \mathbf{y} \quad \text{(when } X^\top X \text{ is invertible)}
```

With a single feature, this reduces to two short formulas: the slope is the covariance of x and y divided by the variance of x, and the line passes through the point of means.

```math
\hat{w}_1 = \frac{\sum_i (x_i - \bar{x})(y_i - \bar{y})}{\sum_i (x_i - \bar{x})^2}, \qquad \hat{w}_0 = \bar{y} - \hat{w}_1 \bar{x}
```

**Measuring fit.** The *residual* of example i is eᵢ = yᵢ − ŷᵢ. Two standard summaries: RMSE, the square root of the MSE, in the target's own units; and R², the share of the target's variance the model explains (1 is perfect, 0 is no better than always predicting the mean):

```math
R^2 = 1 - \frac{\text{SSE}}{\text{SST}} = 1 - \frac{\sum_i (y_i - \hat{y}_i)^2}{\sum_i (y_i - \bar{y})^2}
```

**Notation**

| Symbol | Meaning | Shape |
| --- | --- | --- |
| n | Number of examples | scalar |
| d | Number of features | scalar |
| p | Number of weights, d + 1 | scalar |
| xᵢ | Feature vector of example i | d |
| y | Targets | n |
| X | Design matrix, first column all ones | n × p |
| w | Weights; w₀ is the intercept | p |
| ŷ | Predictions | n |
| e = y − ŷ | Residuals | n |

**Assumptions.** What you need depends on what you want from the model.

- **To predict well,** you need only two things: future data must resemble the training data, and a weighted sum of your features must capture the pattern well enough.
- **To trust the classical statistics** (standard errors, confidence intervals, p-values), the usual assumptions are remembered as LINE: **L**inearity (the average of y given x is a weighted sum of the features), **I**ndependent errors, **N**ormally distributed errors (needed for exact results on small samples), and **E**qual error variance across examples. In addition, no feature can be an exact linear combination of the others, so that XᵀX is invertible. The L4 layer shows which result depends on which assumption.

## [L2] Worked example by hand

Using the five students from the chart, the best line is ŷ = 2.2 + 0.6x, it explains 60% of the variation in scores (R² = 0.6), and the same answer comes out of the matrix formula. Every step is below; you need only a pencil.

**Step 1: the means.** x̄ = (1 + 2 + 3 + 4 + 5) / 5 = 3 hours, and ȳ = (2 + 4 + 5 + 4 + 5) / 5 = 4 points.

**Step 2: deviations from the means, and their products.**

| Student | x (hours) | y (score) | x − x̄ | y − ȳ | (x − x̄)(y − ȳ) | (x − x̄)² |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 2 | −2 | −2 | 4 | 4 |
| 2 | 2 | 4 | −1 | 0 | 0 | 1 |
| 3 | 3 | 5 | 0 | 1 | 0 | 0 |
| 4 | 4 | 4 | 1 | 0 | 0 | 1 |
| 5 | 5 | 5 | 2 | 1 | 2 | 4 |
| **Sum** | 15 | 20 | 0 | 0 | **6** | **10** |

**Step 3: the slope.** ŵ₁ = 6 / 10 = 0.6 points per hour.

**Step 4: the intercept.** ŵ₀ = ȳ − ŵ₁x̄ = 4 − 0.6 × 3 = 2.2 points.

**Step 5: predictions and residuals.**

| x | y | ŷ = 2.2 + 0.6x | e = y − ŷ | e² |
| --- | --- | --- | --- | --- |
| 1 | 2 | 2.8 | −0.8 | 0.64 |
| 2 | 4 | 3.4 | 0.6 | 0.36 |
| 3 | 5 | 4.0 | 1.0 | 1.00 |
| 4 | 4 | 4.6 | −0.6 | 0.36 |
| 5 | 5 | 5.2 | −0.2 | 0.04 |
| **Sum** |  |  | **0** | **2.40** |

**Step 6: quality of fit.** SSE = 2.4. The total variation around the mean is SST = 4 + 0 + 1 + 0 + 1 = 6. So R² = 1 − 2.4 / 6 = 0.6, the MSE is 2.4 / 5 = 0.48, and the RMSE is √0.48 ≈ 0.69 points.

**Step 7: the same answer from the matrix formula.** With a column of ones for the intercept:

```math
X^\top X = \begin{bmatrix} 5 & 15 \\ 15 & 55 \end{bmatrix}, \quad X^\top \mathbf{y} = \begin{bmatrix} 20 \\ 66 \end{bmatrix}, \quad (X^\top X)^{-1} = \frac{1}{50}\begin{bmatrix} 55 & -15 \\ -15 & 5 \end{bmatrix}
```

```math
\hat{\mathbf{w}} = \frac{1}{50}\begin{bmatrix} 55 \cdot 20 - 15 \cdot 66 \\ -15 \cdot 20 + 5 \cdot 66 \end{bmatrix} = \frac{1}{50}\begin{bmatrix} 110 \\ 30 \end{bmatrix} = \begin{bmatrix} 2.2 \\ 0.6 \end{bmatrix}
```

**Two checks that always hold when the model has an intercept:** the residuals sum to exactly zero, and the line passes through the point of means (3, 4). The L3 layer shows why.

**Using the model.** A student who studies 4.5 hours is predicted to score 2.2 + 0.6 × 4.5 = 4.9. A prediction for 20 hours (14.2 points) would be meaningless: the data only covers 1 to 5 hours, and nothing guarantees the line continues outside that range. Predicting outside the data's range is called *extrapolation*, and it is one of the most common ways linear models are misused.

## [L2] Python

Three from-scratch solvers all reproduce the hand calculation exactly, and on a larger synthetic problem the from-scratch solver agrees with scikit-learn to about 10⁻¹⁵. Both listings were run with Python 3.15, NumPy 2.5.5 and scikit-learn 1.10.0; the output shown is their actual output.

**From scratch.** Three ways to find the same weights: the normal equations, an SVD-based least-squares solver, and gradient descent.

```python
"""Linear regression from scratch with NumPy (file: linear_regression.py)."""
import numpy as np


def add_bias(X: np.ndarray) -> np.ndarray:
    """Prepend a column of ones so the intercept is learned like any other weight."""
    return np.hstack([np.ones((X.shape[0], 1)), X])


def fit_normal_equations(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Solve (X^T X) w = X^T y. Fine for small, well-conditioned problems."""
    Xb = add_bias(X)
    return np.linalg.solve(Xb.T @ Xb, Xb.T @ y)  # never form the inverse explicitly


def fit_lstsq(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """SVD-based least squares: the robust default, also handles rank-deficient X."""
    w, *_ = np.linalg.lstsq(add_bias(X), y, rcond=None)
    return w


def fit_gradient_descent(X: np.ndarray, y: np.ndarray, lr: float = 0.05,
                         epochs: int = 5000) -> np.ndarray:
    """Batch gradient descent on the mean squared error."""
    Xb = add_bias(X)
    n, p = Xb.shape
    w = np.zeros(p)
    for _ in range(epochs):
        grad = (2.0 / n) * Xb.T @ (Xb @ w - y)  # gradient of the MSE
        w -= lr * grad
    return w


def predict(w: np.ndarray, X: np.ndarray) -> np.ndarray:
    return add_bias(X) @ w


def r2_score(y: np.ndarray, y_hat: np.ndarray) -> float:
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return 1.0 - ss_res / ss_tot


if __name__ == "__main__":
    # The worked example: hours studied -> test score
    X = np.array([[1.0], [2.0], [3.0], [4.0], [5.0]])
    y = np.array([2.0, 4.0, 5.0, 4.0, 5.0])

    for name, fit in [("normal equations", fit_normal_equations),
                      ("lstsq (SVD)", fit_lstsq),
                      ("gradient descent", fit_gradient_descent)]:
        w = fit(X, y)
        print(f"{name:17s} intercept={w[0]:.4f} slope={w[1]:.4f} "
              f"R2={r2_score(y, predict(w, X)):.4f}")
```

```text
normal equations  intercept=2.2000 slope=0.6000 R2=0.6000
lstsq (SVD)       intercept=2.2000 slope=0.6000 R2=0.6000
gradient descent  intercept=2.2000 slope=0.6000 R2=0.6000
```

**With scikit-learn, on a bigger problem.** Synthetic data with known true weights shows that the fit recovers them, and that the from-scratch solver and the library agree.

```python
"""Recover known weights from synthetic data, then compare with scikit-learn."""
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from linear_regression import fit_lstsq, predict

rng = np.random.default_rng(seed=0)
n, d = 1_000, 3
true_w = np.array([4.0, 2.0, -3.0, 0.5])          # intercept, then 3 feature weights
X = rng.normal(size=(n, d))
y = true_w[0] + X @ true_w[1:] + rng.normal(scale=1.0, size=n)   # noise sd = 1

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0)

w = fit_lstsq(X_train, y_train)
print("from scratch:", np.round(w, 3))

model = LinearRegression().fit(X_train, y_train)
print("scikit-learn:", np.round(np.r_[model.intercept_, model.coef_], 3))

y_pred = model.predict(X_test)
print(f"test RMSE = {mean_squared_error(y_test, y_pred) ** 0.5:.3f}")
print(f"test R2   = {r2_score(y_test, y_pred):.3f}")
print("max |difference| between the two:", np.abs(predict(w, X_test) - y_pred).max())
```

```text
from scratch: [ 4.041  1.948 -2.954  0.55 ]
scikit-learn: [ 4.041  1.948 -2.954  0.55 ]
test RMSE = 1.029
test R2   = 0.922
max |difference| between the two: 5.329070518200751e-15
```

**Reading the output.** The estimates (4.04, 1.95, −2.95, 0.55) are close to the true weights (4, 2, −3, 0.5) but not equal, because of the noise; the L4 layer quantifies how close to expect. The test RMSE of 1.03 is almost exactly the noise level of 1.0, which means the model has captured everything that can be predicted: the rest is noise.

**Habits worth forming now:**

- Always evaluate on data the model did not see during training (here, the 20% test split).
- Compare against the simplest baseline, always predicting the training mean. An R² near 0 on test data means you have not beaten it.
- Prefer `np.linalg.lstsq` or scikit-learn over hand-written normal equations: they are numerically safer (the L3 layer explains why).

## [L3] Derivations

Three independent arguments (calculus, geometry and probability) all lead to the same normal equations, and that agreement is a large part of why least squares sits at the center of the field. The section then derives gradient descent's speed limit and explains why careful solvers avoid the textbook formula.

### 1. The calculus view: set the gradient to zero

Expand the squared norm:

```math
\lVert \mathbf{y} - X\mathbf{w}\rVert^2 = \mathbf{y}^\top\mathbf{y} - 2\mathbf{w}^\top X^\top \mathbf{y} + \mathbf{w}^\top X^\top X \mathbf{w}
```

Using two identities from chapter [1.5](../../part-01-mathematical-foundations/05-matrix-calculus.md), ∇(aᵀw) = a and ∇(wᵀAw) = 2Aw for symmetric A:

```math
\nabla_{\mathbf{w}} \lVert \mathbf{y} - X\mathbf{w}\rVert^2 = -2X^\top\mathbf{y} + 2X^\top X\mathbf{w} = -2X^\top(\mathbf{y} - X\mathbf{w})
```

Setting it to zero gives XᵀXŵ = Xᵀy. The Hessian is 2XᵀX, and for any vector v, vᵀXᵀXv = ‖Xv‖² ≥ 0. So the loss is convex, and every stationary point is a global minimum. If the columns of X are linearly independent, ‖Xv‖² > 0 for every v ≠ 0, the Hessian is positive definite, and the minimizer is unique.

**The one-feature formulas.** Write the loss as Σ(yᵢ − w₀ − w₁xᵢ)² and set both partial derivatives to zero:

```math
\frac{\partial}{\partial w_0}: \; \sum_i (y_i - w_0 - w_1 x_i) = 0 \qquad\qquad \frac{\partial}{\partial w_1}: \; \sum_i x_i (y_i - w_0 - w_1 x_i) = 0
```

The first equation says the residuals sum to zero; dividing by n gives ȳ = w₀ + w₁x̄, so the line passes through the point of means. Substituting w₀ = ȳ − w₁x̄ into the second equation gives w₁ = Σ(xᵢ − x̄)(yᵢ − ȳ) / Σ(xᵢ − x̄)². These are the two checks from the worked example.

### 2. The geometric view: projection

View y as one point in n-dimensional space, with one coordinate per example. As w varies, Xw sweeps out the *column space* of X, a flat subspace of dimension p. Minimizing ‖y − Xw‖ means finding the point of that subspace closest to y, and the closest point is the orthogonal projection. The residual must therefore be perpendicular to every column of X:

```math
X^\top(\mathbf{y} - X\hat{\mathbf{w}}) = \mathbf{0}
```

This is the normal equations again; "normal" means perpendicular. The projection is done by the *hat matrix* H, which "puts the hat on y":

```math
\hat{\mathbf{y}} = H\mathbf{y}, \qquad H = X(X^\top X)^{-1}X^\top, \qquad H^\top = H, \quad H^2 = H, \quad \mathop{\mathrm{tr}}(H) = p
```

Three consequences follow directly. First, because the residual is perpendicular to the fitted values, Pythagoras splits the variation: SST = SSR + SSE, where SSR = ‖ŷ − ȳ‖². So R² = SSR / SST lies between 0 and 1, and it equals the squared correlation between y and ŷ. Second, the diagonal entry hᵢᵢ is the *leverage* of example i: how strongly yᵢ pulls on its own fitted value (used in the L3 practice layer). Third, tr(H) = p counts the model's degrees of freedom, which reappears in the L4 theory.

### 3. The probabilistic view: maximum likelihood

Assume each target is the model's prediction plus Gaussian noise: yᵢ = wᵀx̃ᵢ + εᵢ, with εᵢ independent and normally distributed with mean 0 and variance σ². The log-likelihood of the data is:

```math
\log p(\mathbf{y} \mid X, \mathbf{w}, \sigma^2) = -\frac{n}{2}\log(2\pi\sigma^2) - \frac{1}{2\sigma^2}\lVert \mathbf{y} - X\mathbf{w}\rVert^2
```

Only the last term depends on w, so maximizing the likelihood is the same as minimizing the squared error: least squares *is* maximum likelihood under Gaussian noise. Maximizing over σ² as well gives σ̂² = SSE / n, which is biased low; the unbiased estimate is SSE / (n − p), proved in the L4 layer.

This view answers "why squares?": the loss encodes what you believe about the noise. Laplace-distributed noise gives the absolute-error loss (median regression); heavy-tailed noise gives robust losses such as Huber's; and a Gaussian *prior* on the weights gives ridge regression (chapter [12.2](../02-regularization/README.md)).

### 4. Gradient descent and its speed limit

Gradient descent repeatedly steps against the gradient with step size (learning rate) η:

```math
\mathbf{w}_{t+1} = \mathbf{w}_t - \eta \nabla L(\mathbf{w}_t) = \mathbf{w}_t - \frac{2\eta}{n} X^\top (X\mathbf{w}_t - \mathbf{y})
```

Because the gradient is zero at ŵ, the error evolves linearly. With A = (2/n)XᵀX, the Hessian of the MSE:

```math
\mathbf{w}_{t} - \hat{\mathbf{w}} = (I - \eta A)^{t} (\mathbf{w}_0 - \hat{\mathbf{w}})
```

In the eigenbasis of A, the error along each eigenvector shrinks by a factor |1 − ηλᵢ| per step. So gradient descent converges exactly when 0 < η < 2/λ\_max, and the best fixed step, η = 2/(λ\_min + λ\_max), shrinks the error by (κ − 1)/(κ + 1) per step, where κ = λ\_max/λ\_min is the *condition number*. When κ is large, convergence is slow.

**In numbers, on the worked example:** A has eigenvalues 0.338 and 23.66, so κ ≈ 70, the step must stay below 2/23.66 ≈ 0.085, and with η = 0.05 it takes 848 steps to get both weights within 10⁻⁶ of the answer. Centering the feature (using x − 3 instead of x) makes A diagonal with eigenvalues 2 and 4, so κ = 2; then η = 0.4 reaches the same accuracy in 27 steps. This is the mathematical reason for scaling features before using gradient methods.

**Stochastic gradient descent (SGD)** replaces the full gradient with the gradient on one example or a small batch. That estimate is unbiased but noisy, so SGD needs a decreasing step size or averaging to settle; in exchange, each step costs O(p) instead of O(np), which is what makes it the method of choice for huge datasets (chapters [1.9](../../part-01-mathematical-foundations/09-optimization.md) and 13.6).

### 5. Why careful solvers avoid the textbook formula

The formula ŵ = (XᵀX)⁻¹Xᵀy is right in exact arithmetic but risky in floating point. Forming XᵀX squares the condition number: κ(XᵀX) = κ(X)². Roughly, each factor of 10 in the condition number costs one of the \~16 significant digits of a 64-bit float.

**QR decomposition** writes X = QR, with Q having orthonormal columns and R upper triangular. Because Q preserves lengths, the problem reduces to a triangular system with the original conditioning:

```math
R\,\hat{\mathbf{w}} = Q^\top \mathbf{y} \quad \text{(solved by back substitution)}
```

**The singular value decomposition (SVD)** writes X = UΣVᵀ and gives the solution through the pseudo-inverse X⁺. Σ⁺ inverts the non-zero singular values and zeroes the (near-)zero ones, so the SVD also handles rank-deficient X, returning the minimum-norm solution among all minimizers:

```math
\hat{\mathbf{w}} = V\Sigma^{+}U^\top\mathbf{y} = X^{+}\mathbf{y}
```

**A measured example.** Polynomial features 1, x, …, x⁷ on 200 points in \[0, 1\] give κ(X) = 1.2 × 10⁵ and κ(XᵀX) = 1.4 × 10¹⁰. Solving for known true weights (no noise), the relative error in w was 2.4 × 10⁻⁷ with the normal equations, 3.1 × 10⁻¹² with QR, and 6.1 × 10⁻¹³ with the SVD (`np.linalg.lstsq`): five orders of magnitude, as κ versus κ² predicts.

| Solver | Approximate cost (flops) | Numerical behavior | Use when |
| --- | --- | --- | --- |
| Normal equations + Cholesky | np² + p³/3 | Squares the condition number | Well-conditioned data, n ≫ p, or data streamed as running sums (L4 layer) |
| QR (Householder) | 2np² − 2p³/3 | Stable | The standard dense default |
| SVD | about 2np² + 11p³ | Most stable; handles rank deficiency | Ill-conditioned or rank-deficient X |
| Gradient descent, SGD | O(np) per pass over the data | Speed depends on κ and feature scaling | Huge n, online or streaming data |
| Conjugate gradient, LSQR | O(non-zeros of X) per iteration | Stable; iterations grow with κ | Large sparse problems |

Costs for the dense methods follow Golub and Van Loan's *Matrix Computations* (see Further reading).

## [L3] In practice

In real projects, linear regression rarely fails because of the solver. It fails because of the features, the data, or how the result is read. This layer is a working checklist.

### A workflow that avoids most mistakes

1. Split the data into training and test sets *before* any preprocessing.
2. Fit a baseline that always predicts the training mean, then a plain linear model.
3. Put all preprocessing (scaling, encoding, imputing) inside a pipeline, so it is fitted on training data only.
4. Inspect residual plots before trusting any number.
5. Evaluate on the test set with RMSE or MAE, and R².
6. Only then add complexity: new features, regularization (12.2), or a different model.

### Preparing features

- **Scaling.** The closed-form solution's predictions do not change when features are rescaled; only the coefficients rescale. Scaling still matters for gradient-based training (derivation 4), for regularization (12.2), and for comparing coefficients. Standardize with the *training* mean and standard deviation.
- **Categories.** Use one-hot encoding. When the model has an intercept, drop one level: otherwise the one-hot columns sum to the intercept column, XᵀX is singular, and coefficients are undefined (the "dummy variable trap"). Each remaining coefficient is then the difference from the dropped reference level. Never feed codes such as zip codes, or 1/2/3 for low/medium/high, as plain numbers unless the spacing really means something.
- **Curves and interactions.** Take logarithms of skewed positive quantities such as prices and incomes; add polynomial or spline terms for curves; add products such as size × location when one feature's effect depends on another.
- **Missing values.** Impute with training statistics, and add a 0/1 "was missing" column, because missingness itself often carries signal.

### A complete example: pipeline, evaluation, then inference

Synthetic housing data in which the true model is linear in log(price). The prediction part uses scikit-learn; the inference part uses statsmodels (0.15.0) to get standard errors and confidence intervals.

```python
"""A realistic workflow: preprocessing pipeline, held-out evaluation, then inference."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Synthetic housing data: the true model is linear in log(price)
rng = np.random.default_rng(seed=42)
n = 2_000
df = pd.DataFrame({
    "size_m2": rng.uniform(40, 200, n),
    "age_years": rng.uniform(0, 60, n),
    "city": rng.choice(["Ankara", "Istanbul", "Izmir"], n),
})
city_effect = df["city"].map({"Ankara": 0.0, "Istanbul": 0.35, "Izmir": 0.15})
log_price = (11.0 + 0.008 * df["size_m2"] - 0.004 * df["age_years"]
             + city_effect + rng.normal(0, 0.1, n))
df["price"] = np.exp(log_price)

train, test = train_test_split(df, test_size=0.25, random_state=0)  # split FIRST

# 1) Prediction: scaler and encoder are fitted on training data only, inside the pipeline
features = ["size_m2", "age_years", "city"]
prep = ColumnTransformer([
    ("num", StandardScaler(), ["size_m2", "age_years"]),
    ("cat", OneHotEncoder(drop="first"), ["city"]),      # drop one level: no dummy trap
])
model = make_pipeline(prep, LinearRegression())
model.fit(train[features], np.log(train["price"]))

pred_price = np.exp(model.predict(test[features]))
baseline = np.full(len(test), np.exp(np.log(train["price"]).mean()))
print(f"test MAE, model:    {mean_absolute_error(test['price'], pred_price):>10,.0f}")
print(f"test MAE, baseline: {mean_absolute_error(test['price'], baseline):>10,.0f}")

# 2) Inference: coefficients with standard errors and 95% confidence intervals
ols = smf.ols("np.log(price) ~ size_m2 + age_years + C(city)", data=train).fit()
table = pd.DataFrame({"coef": ols.params, "std err": ols.bse,
                      "ci low": ols.conf_int()[0], "ci high": ols.conf_int()[1]})
print(table.round(4).to_string())
```

```text
test MAE, model:        14,684
test MAE, baseline:     58,185
                        coef  std err   ci low  ci high
Intercept            10.9959   0.0094  10.9775  11.0143
C(city)[T.Istanbul]   0.3451   0.0065   0.3324   0.3578
C(city)[T.Izmir]      0.1430   0.0065   0.1303   0.1558
size_m2               0.0081   0.0001   0.0080   0.0082
age_years            -0.0040   0.0002  -0.0043  -0.0037
```

**Reading it.** The model cuts the baseline's error by about 75%. Because the target is log(price), a coefficient w means a factor of e^w: the Istanbul coefficient of 0.345 means prices about 41% higher than in Ankara (the reference level) for the same size and age, and each extra square meter adds about 0.8%. Every confidence interval contains the true value used to generate the data.

### Diagnosing problems

| What you see | Likely cause | What to do |
| --- | --- | --- |
| A curved pattern in residuals plotted against fitted values | A missing nonlinearity | Transform features, add polynomial or spline terms, or use a nonlinear model |
| Residual spread that grows with the fitted value (a funnel) | Unequal error variance (heteroscedasticity) | Log-transform the target, use weighted least squares, or report robust standard errors |
| A few points with huge residuals or leverage | Outliers, data errors, extreme inputs | Check the data; compute Cook's distance; try a robust loss (Huber) or RANSAC |
| Coefficients that flip sign between retrains, with huge standard errors | Correlated features (multicollinearity) | Check variance inflation factors; drop or combine features; use ridge (12.2) |
| Residuals correlated over time | Autocorrelation in time-series data | Add lagged features, use time-series models (12.13), or Newey–West standard errors |
| High training R², low test R² | Too many features for the data, or leakage | Remove features, regularize, audit for leakage |
| A test score that looks too good to be true | Leakage: a feature carries information about the target that will not exist at prediction time | Audit every feature's source and timing |

**Leverage and influence.** The leverage hᵢᵢ averages p/n; points above 2p/n to 3p/n deserve a look. Cook's distance combines residual and leverage into one measure of how much the fit moves when example i is removed:

```math
D_i = \frac{e_i^2}{p\,s^2}\cdot\frac{h_{ii}}{(1 - h_{ii})^2}, \qquad s^2 = \frac{\text{SSE}}{n - p}
```

Common rules of thumb flag Dᵢ > 1 or Dᵢ > 4/n. Investigate flagged points; do not delete them automatically.

**Multicollinearity.** The variance inflation factor of feature j is VIFⱼ = 1 / (1 − Rⱼ²), where Rⱼ² comes from regressing feature j on all the other features. Values above 5 to 10 signal trouble for interpreting individual coefficients, though predictions can remain accurate.

### Reading coefficients correctly

- A coefficient is the expected change in the prediction per unit of its feature, *holding the other features fixed*. When features move together in reality, "holding fixed" may describe a situation that never occurs.
- Coefficients depend on units. Compare standardized coefficients, or better, the effect of a realistic change.
- With a log target, a coefficient w means a factor of e^w, roughly a 100w% change when w is small.
- A coefficient measures association, not causation (12.16).

### Choosing a metric

- **RMSE:** in the target's units, and punishes large errors heavily.
- **MAE:** in the target's units, and more robust to outliers.
- **R²:** scale-free; on test data it can be negative, meaning worse than predicting the mean. For comparing models in-sample, use adjusted R² = 1 − (1 − R²)(n − 1)/(n − d − 1), which penalizes extra features.
- **MAPE:** relative error; breaks down when targets are near zero.

### Common mistakes

- Fitting scalers or imputers on the full dataset before splitting (leakage).
- Extrapolating beyond the range of the training data.
- Judging the model by training R².
- Choosing features and then reading p-values on the same data, which overstates significance.
- Dropping the intercept without a strong reason: the residuals no longer sum to zero, and R² becomes misleading.
- Including identifiers, or features computed after the event being predicted.

### Choosing a tool

| Situation | Tool |
| --- | --- |
| Up to about a million rows and a few thousand dense features | scikit-learn `LinearRegression` (a LAPACK least-squares solver) |
| Standard errors, p-values, confidence intervals | statsmodels `OLS` |
| Huge n, small p | One pass accumulating XᵀX and Xᵀy, then a small solve (L4 layer) |
| Very large, sparse feature sets | `SGDRegressor`, or `scipy.sparse.linalg.lsqr` |

## [L3–L4] Rust

A dependency-free Rust implementation reproduces the hand calculation and passes five tests. It fits 1,000,000 rows × 10 features in one streaming pass in about 43–66 ms on a single core, or 25–35 ms on two cores with rayon. All code was built and run with Rust 1.100 (edition 2024); clippy reports no warnings.

### Design

The implementation is built around the normal equations' *sufficient statistics*: XᵀX (p × p) and Xᵀy (length p) contain everything needed to fit the model. An `Accumulator` adds one row at a time, so the data never has to fit in memory, and two accumulators can be merged, so the work can be split across threads or machines. Solving uses a Cholesky factorization of XᵀX. The numerical caveat from derivation 5 applies: this approach squares the condition number, so it suits well-conditioned, standardized features (the L4 layer covers the fixes). Errors are values (`Result<_, FitError>`), not panics, and there is no `unsafe` code.

### The library: `src/lib.rs`

Create the project with `cargo new --lib linreg-rs`; it needs no dependencies.

```rust
//! Linear regression from scratch, with no external crates.
//!
//! `Accumulator` gathers the sufficient statistics X^T X and X^T y in one pass,
//! so data can be streamed or split across machines; `LinearModel` holds the
//! fitted weights (weights[0] is the intercept).

use std::fmt;

/// Everything that can go wrong while fitting.
#[derive(Debug, Clone, PartialEq)]
pub enum FitError {
    EmptyData,
    DimensionMismatch {
        expected: usize,
        found: usize,
    },
    /// X^T X is singular or numerically close to it (e.g. duplicated features).
    NotPositiveDefinite,
}

impl fmt::Display for FitError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FitError::EmptyData => write!(f, "no training examples"),
            FitError::DimensionMismatch { expected, found } => {
                write!(f, "expected {expected} values, found {found}")
            }
            FitError::NotPositiveDefinite => {
                write!(f, "X^T X is singular: features are linearly dependent")
            }
        }
    }
}

impl std::error::Error for FitError {}

/// Running sums of X^T X and X^T y, with the intercept column built in.
#[derive(Debug, Clone)]
pub struct Accumulator {
    p: usize,      // number of weights = features + 1
    n: usize,      // examples seen
    xtx: Vec<f64>, // p x p, row-major; only the upper triangle is updated
    xty: Vec<f64>, // length p
    row: Vec<f64>, // scratch buffer holding [1, x_1, ..., x_d]
}

impl Accumulator {
    pub fn new(n_features: usize) -> Self {
        let p = n_features + 1;
        Self {
            p,
            n: 0,
            xtx: vec![0.0; p * p],
            xty: vec![0.0; p],
            row: vec![1.0; p],
        }
    }

    /// Add one example. Cost: O(p^2) time, no allocation.
    pub fn add(&mut self, x: &[f64], y: f64) -> Result<(), FitError> {
        let p = self.p;
        if x.len() != p - 1 {
            return Err(FitError::DimensionMismatch {
                expected: p - 1,
                found: x.len(),
            });
        }
        self.row[1..].copy_from_slice(x);
        for i in 0..p {
            let zi = self.row[i];
            self.xty[i] += zi * y;
            // Upper triangle of row i: entries (i, i..p).
            let upper = &mut self.xtx[i * p + i..(i + 1) * p];
            for (dst, &zj) in upper.iter_mut().zip(&self.row[i..]) {
                *dst += zi * zj;
            }
        }
        self.n += 1;
        Ok(())
    }

    /// Combine with statistics gathered elsewhere (another thread, shard or machine).
    pub fn merge(&mut self, other: &Accumulator) -> Result<(), FitError> {
        if other.p != self.p {
            return Err(FitError::DimensionMismatch {
                expected: self.p,
                found: other.p,
            });
        }
        self.xtx
            .iter_mut()
            .zip(&other.xtx)
            .for_each(|(a, b)| *a += b);
        self.xty
            .iter_mut()
            .zip(&other.xty)
            .for_each(|(a, b)| *a += b);
        self.n += other.n;
        Ok(())
    }

    /// Solve the normal equations (X^T X) w = X^T y by Cholesky factorization.
    pub fn solve(&self) -> Result<LinearModel, FitError> {
        if self.n == 0 {
            return Err(FitError::EmptyData);
        }
        let p = self.p;
        let mut a = self.xtx.clone();
        for i in 0..p {
            for j in 0..i {
                a[i * p + j] = a[j * p + i]; // mirror the upper triangle
            }
        }
        let weights = cholesky_solve(&mut a, &self.xty, p)?;
        Ok(LinearModel { weights })
    }
}

/// Solve A w = b for symmetric positive definite A (overwritten with its factor L).
fn cholesky_solve(a: &mut [f64], b: &[f64], p: usize) -> Result<Vec<f64>, FitError> {
    // Factor A = L L^T, storing L in the lower triangle of `a`.
    for j in 0..p {
        let original = a[j * p + j];
        let mut d = original;
        for k in 0..j {
            d -= a[j * p + k] * a[j * p + k];
        }
        // Reject pivots that are not clearly positive relative to the original entry.
        let tolerance = 1e-12 * original.abs().max(1.0);
        if d.is_nan() || d <= tolerance {
            return Err(FitError::NotPositiveDefinite);
        }
        let ljj = d.sqrt();
        a[j * p + j] = ljj;
        for i in (j + 1)..p {
            let mut s = a[i * p + j];
            for k in 0..j {
                s -= a[i * p + k] * a[j * p + k];
            }
            a[i * p + j] = s / ljj;
        }
    }
    // Forward substitution: L z = b.
    let mut z = vec![0.0; p];
    for i in 0..p {
        let s: f64 = (0..i).map(|k| a[i * p + k] * z[k]).sum();
        z[i] = (b[i] - s) / a[i * p + i];
    }
    // Back substitution: L^T w = z.
    let mut w = vec![0.0; p];
    for i in (0..p).rev() {
        let s: f64 = ((i + 1)..p).map(|k| a[k * p + i] * w[k]).sum();
        w[i] = (z[i] - s) / a[i * p + i];
    }
    Ok(w)
}

/// A fitted model: prediction = weights[0] + sum_j weights[j+1] * x[j].
#[derive(Debug, Clone, PartialEq)]
pub struct LinearModel {
    pub weights: Vec<f64>,
}

impl LinearModel {
    /// Closed-form fit through the normal equations.
    pub fn fit(x: &[Vec<f64>], y: &[f64]) -> Result<Self, FitError> {
        check_shapes(x, y)?;
        let mut acc = Accumulator::new(x[0].len());
        for (xi, &yi) in x.iter().zip(y) {
            acc.add(xi, yi)?;
        }
        acc.solve()
    }

    /// Batch gradient descent on the mean squared error.
    pub fn fit_gd(x: &[Vec<f64>], y: &[f64], lr: f64, epochs: usize) -> Result<Self, FitError> {
        check_shapes(x, y)?;
        let n = x.len() as f64;
        let mut model = LinearModel {
            weights: vec![0.0; x[0].len() + 1],
        };
        let mut grad = vec![0.0; model.weights.len()];
        for _ in 0..epochs {
            grad.iter_mut().for_each(|g| *g = 0.0);
            for (xi, &yi) in x.iter().zip(y) {
                let err = model.predict_one(xi) - yi;
                grad[0] += err;
                for (g, &xij) in grad[1..].iter_mut().zip(xi) {
                    *g += err * xij;
                }
            }
            for (w, g) in model.weights.iter_mut().zip(&grad) {
                *w -= lr * 2.0 / n * g;
            }
        }
        Ok(model)
    }

    pub fn predict_one(&self, x: &[f64]) -> f64 {
        self.weights[0]
            + self.weights[1..]
                .iter()
                .zip(x)
                .map(|(w, xi)| w * xi)
                .sum::<f64>()
    }

    pub fn predict(&self, x: &[Vec<f64>]) -> Vec<f64> {
        x.iter().map(|xi| self.predict_one(xi)).collect()
    }
}

/// Coefficient of determination: 1 - SSE / SST.
pub fn r2_score(y: &[f64], y_hat: &[f64]) -> f64 {
    let mean = y.iter().sum::<f64>() / y.len() as f64;
    let sse: f64 = y.iter().zip(y_hat).map(|(a, b)| (a - b).powi(2)).sum();
    let sst: f64 = y.iter().map(|a| (a - mean).powi(2)).sum();
    1.0 - sse / sst
}

fn check_shapes(x: &[Vec<f64>], y: &[f64]) -> Result<(), FitError> {
    if x.is_empty() {
        return Err(FitError::EmptyData);
    }
    if x.len() != y.len() {
        return Err(FitError::DimensionMismatch {
            expected: x.len(),
            found: y.len(),
        });
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn worked_example() -> (Vec<Vec<f64>>, Vec<f64>) {
        let x = vec![vec![1.0], vec![2.0], vec![3.0], vec![4.0], vec![5.0]];
        let y = vec![2.0, 4.0, 5.0, 4.0, 5.0];
        (x, y)
    }

    fn close(a: f64, b: f64) -> bool {
        (a - b).abs() < 1e-9
    }

    #[test]
    fn matches_the_hand_calculation() {
        let (x, y) = worked_example();
        let m = LinearModel::fit(&x, &y).unwrap();
        assert!(close(m.weights[0], 2.2) && close(m.weights[1], 0.6));
        assert!(close(r2_score(&y, &m.predict(&x)), 0.6));
    }

    #[test]
    fn gradient_descent_agrees_with_closed_form() {
        let (x, y) = worked_example();
        let gd = LinearModel::fit_gd(&x, &y, 0.05, 5_000).unwrap();
        assert!(close(gd.weights[0], 2.2) && close(gd.weights[1], 0.6));
    }

    #[test]
    fn merged_shards_equal_one_pass() {
        let (x, y) = worked_example();
        let (mut left, mut right) = (Accumulator::new(1), Accumulator::new(1));
        for (i, (xi, &yi)) in x.iter().zip(&y).enumerate() {
            if i < 2 {
                left.add(xi, yi).unwrap()
            } else {
                right.add(xi, yi).unwrap()
            }
        }
        left.merge(&right).unwrap();
        assert_eq!(left.solve().unwrap(), LinearModel::fit(&x, &y).unwrap());
    }

    #[test]
    fn duplicated_feature_is_rejected() {
        let x = vec![vec![1.0, 1.0], vec![2.0, 2.0], vec![3.0, 3.0]];
        let y = vec![1.0, 2.0, 3.0];
        assert_eq!(LinearModel::fit(&x, &y), Err(FitError::NotPositiveDefinite));
    }

    #[test]
    fn wrong_shapes_are_rejected() {
        let x = vec![vec![1.0], vec![2.0]];
        assert_eq!(
            LinearModel::fit(&x, &[1.0]),
            Err(FitError::DimensionMismatch {
                expected: 2,
                found: 1
            })
        );
    }
}
```

`cargo test` runs the five tests: `test result: ok. 5 passed; 0 failed`.

### A program that uses it: `src/main.rs`

It fits the worked example, then times one pass over 1,000,000 rows × 10 features stored contiguously. A tiny built-in random generator keeps the crate dependency-free.

```rust
use linreg_rs::{Accumulator, LinearModel, r2_score};
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // The worked example: hours studied -> test score.
    let x = vec![vec![1.0], vec![2.0], vec![3.0], vec![4.0], vec![5.0]];
    let y = vec![2.0, 4.0, 5.0, 4.0, 5.0];
    let model = LinearModel::fit(&x, &y)?;
    println!(
        "intercept = {:.4}, slope = {:.4}, R2 = {:.4}",
        model.weights[0],
        model.weights[1],
        r2_score(&y, &model.predict(&x))
    );

    // One pass over 1,000,000 rows x 10 features, stored contiguously (row-major).
    let (n, d) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        // xorshift64: a tiny pseudo-random generator, good enough for a demo
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w: Vec<f64> = (0..=d).map(|j| j as f64).collect(); // 0, 1, ..., 10
    let data: Vec<f64> = (0..n * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = data
        .chunks_exact(d)
        .map(|row| {
            true_w[0]
                + row
                    .iter()
                    .zip(&true_w[1..])
                    .map(|(a, b)| a * b)
                    .sum::<f64>()
                + 0.1 * uniform()
        })
        .collect();

    let start = Instant::now();
    let mut acc = Accumulator::new(d);
    for (row, &t) in data.chunks_exact(d).zip(&targets) {
        acc.add(row, t)?;
    }
    let big = acc.solve()?;
    println!(
        "1,000,000 x 10 fitted in {:.1} ms",
        start.elapsed().as_secs_f64() * 1e3
    );
    let max_err = big
        .weights
        .iter()
        .zip(&true_w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("max |w - w_true| = {max_err:.4}");
    Ok(())
}
```

```text
$ cargo run --release
intercept = 2.2000, slope = 0.6000, R2 = 0.6000
1,000,000 x 10 fitted in 42.6 ms
max |w - w_true| = 0.0002
```

### Going parallel, and the library route

Because accumulators merge, parallelism is a few lines with rayon: each thread fills its own accumulator and the results are summed. The same program shows the library route with linfa-linear, the classical-ML toolkit described in chapter [2.9](../../part-02-programming-and-tools/09-the-rust-ml-ecosystem.md). Dependencies in `Cargo.toml`: `linfa = "0.9.0"`, `linfa-linear = "0.9.0"`, `ndarray = "0.16"` (the version linfa 0.9 uses), `rayon = "1.12.0"`, plus the crate above as a path dependency.

```rust
use linfa::prelude::*;
use linfa_linear::LinearRegression;
use linreg_rs::Accumulator;
use ndarray::{Array2, array};
use rayon::prelude::*;
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1) The library route: linfa-linear on the worked example.
    let x: Array2<f64> = array![[1.0], [2.0], [3.0], [4.0], [5.0]];
    let y = array![2.0, 4.0, 5.0, 4.0, 5.0];
    let model = LinearRegression::new().fit(&Dataset::new(x, y))?;
    println!(
        "linfa: intercept = {:.4}, slope = {:.4}",
        model.intercept(),
        model.params()[0]
    );

    // 2) Parallel one-pass fit: every thread accumulates its own chunk, then the
    //    partial X^T X and X^T y are merged. Same synthetic data as before.
    let (n, d, chunk) = (1_000_000, 10, 10_000);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w: Vec<f64> = (0..=d).map(|j| j as f64).collect();
    let data: Vec<f64> = (0..n * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = data
        .chunks_exact(d)
        .map(|r| {
            true_w[0]
                + r.iter().zip(&true_w[1..]).map(|(a, b)| a * b).sum::<f64>()
                + 0.1 * uniform()
        })
        .collect();

    let start = Instant::now();
    let acc = data
        .par_chunks(chunk * d)
        .zip(targets.par_chunks(chunk))
        .map(|(rows, ts)| {
            let mut local = Accumulator::new(d);
            for (row, &t) in rows.chunks_exact(d).zip(ts) {
                local.add(row, t).expect("every row has d features");
            }
            local
        })
        .reduce(
            || Accumulator::new(d),
            |mut a, b| {
                a.merge(&b).expect("same number of features");
                a
            },
        );
    let fitted = acc.solve()?;
    println!(
        "parallel ({} threads): 1,000,000 x 10 fitted in {:.1} ms",
        rayon::current_num_threads(),
        start.elapsed().as_secs_f64() * 1e3
    );
    let max_err = fitted
        .weights
        .iter()
        .zip(&true_w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("max |w - w_true| = {max_err:.4}");
    Ok(())
}
```

```text
linfa: intercept = 2.2000, slope = 0.6000
parallel (2 threads): 1,000,000 x 10 fitted in 27.0 ms
max |w - w_true| = 0.0002
```

### Performance, measured honestly

All timings are for 1,000,000 rows × 10 features (plus the intercept), over four runs each, on a 2-core Intel Xeon cloud machine at 2.1 GHz. NumPy 2.5.5 used its bundled OpenBLAS on both cores.

| Method | Time |
| --- | --- |
| Rust parallel accumulator, rayon, 2 threads | 25–35 ms |
| NumPy normal equations (`Xb.T @ Xb`), data already in one matrix | 26–39 ms |
| Rust accumulator, single thread (listing above) | 43–66 ms |
| NumPy normal equations, including building the matrix with the ones column | 48–76 ms |
| NumPy `lstsq` (SVD-based) | 184–274 ms |

**What the numbers say.** A straightforward Rust loop does not beat a tuned BLAS library at dense matrix products; BLAS uses blocked, vectorized, multithreaded kernels. Rust's advantages lie elsewhere:

- **Streaming:** the accumulator needs O(p²) memory however many rows there are, so it can fit a model on data that never fits in RAM.
- **Predictable serving latency:** a prediction is a p-term dot product with no interpreter or garbage collector, which matters for services with strict latency budgets (L4 and L5 layers).
- **Safety:** slices are bounds-checked and shapes are validated, so bad input returns an error instead of corrupting memory.
- **Easy, safe parallelism:** the borrow checker guarantees the threads above share no mutable state.

To go faster, store data column-major and call a BLAS through a crate such as ndarray with a BLAS backend, or process rows in small blocks so the inner loops vectorize.

## [L4] Theory and proofs

Under the classical assumptions, the least-squares estimator is unbiased, has covariance σ²(XᵀX)⁻¹, and is the best linear unbiased estimator (the Gauss–Markov theorem). With Gaussian noise its sampling distribution is known exactly, which gives t-tests and intervals. Its test error exceeds the noise by about σ²p/n, and blows up as p approaches n.

**Setup and notation.** Statisticians write the weights as β. The model is y = Xβ + ε, with X fixed (n × p, full column rank), E\[ε\] = 0 and Cov(ε) = σ²I: errors uncorrelated, with equal variance. Normality is assumed only where stated.

### 1. Unbiasedness and covariance

Substituting the model into the estimator gives β̂ = (XᵀX)⁻¹Xᵀy = β + (XᵀX)⁻¹Xᵀε. Taking expectations and covariances:

```math
\mathbb{E}[\hat{\boldsymbol\beta}] = \boldsymbol\beta, \qquad \mathop{\mathrm{Cov}}(\hat{\boldsymbol\beta}) = (X^\top X)^{-1}X^\top(\sigma^2 I)X(X^\top X)^{-1} = \sigma^2 (X^\top X)^{-1}
```

For a model with an intercept, the variance of a single coefficient separates into three readable factors: the noise, the spread of that feature, and its variance inflation factor (from the L3 practice layer):

```math
\mathop{\mathrm{Var}}(\hat\beta_j) = \frac{\sigma^2}{\sum_i (x_{ij} - \bar{x}_j)^2} \cdot \frac{1}{1 - R_j^2}
```

More data and more spread in xⱼ shrink the uncertainty; correlation with other features inflates it.

### 2. The Gauss–Markov theorem

**Theorem.** Among all estimators that are linear in y and unbiased, least squares has the smallest covariance: for any such estimator β̃, Cov(β̃) − Cov(β̂) is positive semi-definite. Equivalently, Var(aᵀβ̃) ≥ Var(aᵀβ̂) for every vector a. Least squares is BLUE: the Best Linear Unbiased Estimator.

**Proof.** Let β̃ = Cy. Unbiasedness for every β requires CXβ = β for all β, so CX = I. Write C = (XᵀX)⁻¹Xᵀ + D. Then CX = I + DX, so DX = 0. Now:

```math
\mathop{\mathrm{Cov}}(\tilde{\boldsymbol\beta}) = \sigma^2 CC^\top = \sigma^2\left[(X^\top X)^{-1} + (X^\top X)^{-1}(DX)^\top + DX(X^\top X)^{-1} + DD^\top\right] = \mathop{\mathrm{Cov}}(\hat{\boldsymbol\beta}) + \sigma^2 DD^\top
```

and DDᵀ is positive semi-definite. ∎

**Where it stops.** The theorem needs no normality, only uncorrelated, equal-variance errors. But it compares only *linear unbiased* estimators. Biased estimators such as ridge regression, or the James–Stein estimator when p ≥ 3, can have lower mean squared error: accepting a little bias for a large cut in variance is the idea behind regularization (12.2). And if Cov(ε) = σ²Ω with Ω ≠ I (correlated or unequal-variance errors), least squares stays unbiased but is no longer best; generalized least squares, β̂ = (XᵀΩ⁻¹X)⁻¹XᵀΩ⁻¹y, takes its place (Aitken's theorem).

### 3. Estimating the noise: why divide by n − p

**Claim.** E\[SSE\] = σ²(n − p), so s² = SSE / (n − p) is unbiased for σ².

**Proof.** The residuals are e = (I − H)y = (I − H)ε, because (I − H)X = 0. Since I − H is symmetric and idempotent, SSE = εᵀ(I − H)ε. For any fixed matrix A, E\[εᵀAε\] = σ² tr(A), so E\[SSE\] = σ² tr(I − H) = σ²(n − p). ∎

The fit uses up p degrees of freedom. A simulation with n = 50, p = 10 and σ = 1 averaged SSE = 39.93 over 20,000 runs, against the predicted 40.

### 4. Exact inference under Gaussian noise

If ε is normally distributed, then:

```math
\hat{\boldsymbol\beta} \sim \mathcal{N}\!\left(\boldsymbol\beta,\ \sigma^2 (X^\top X)^{-1}\right), \qquad \frac{(n-p)\,s^2}{\sigma^2} \sim \chi^2_{n-p}, \quad \text{independent of } \hat{\boldsymbol\beta}
```

Replacing the unknown σ with s gives a statistic with a t distribution:

```math
t_j = \frac{\hat\beta_j - \beta_j}{s\sqrt{[(X^\top X)^{-1}]_{jj}}} \sim t_{n-p}
```

This yields the 95% confidence interval β̂ⱼ ± tₙ₋ₚ,₀.₉₇₅ · SE(β̂ⱼ) and the test of H₀: βⱼ = 0. To test q coefficients at once, compare a restricted model with the full one: F = \[(SSE\_restricted − SSE\_full)/q\] / \[SSE\_full/(n − p)\], which follows an F distribution with q and n − p degrees of freedom.

**Intervals for predictions** at a new input x₀. The first is for the average response at x₀; the second, wider one is for a single new observation, and it never shrinks below the noise level:

```math
\hat{y}_0 \pm t_{n-p,\,0.975}\; s\sqrt{\mathbf{x}_0^\top (X^\top X)^{-1}\mathbf{x}_0} \qquad\qquad \hat{y}_0 \pm t_{n-p,\,0.975}\; s\sqrt{1 + \mathbf{x}_0^\top (X^\top X)^{-1}\mathbf{x}_0}
```

Both widen as x₀ moves away from the center of the data, which is the formal reason extrapolation is risky.

**The worked example, revisited.** s² = 2.4 / (5 − 2) = 0.8, and the slope entry of (XᵀX)⁻¹ is 5/50 = 0.1, so SE(slope) = √0.08 ≈ 0.283. With t₃,₀.₉₇₅ = 3.182, the 95% interval for the slope is 0.6 ± 0.90, from −0.30 to 1.50. It contains zero: five students are not enough to rule out "studying has no effect". A point estimate without its uncertainty can badly mislead.

### 5. Generalization: how much worse is test error?

**Fixed design.** Measured on the training inputs, the expected training MSE is σ²(1 − p/n), while the expected error on fresh noise at the same inputs is σ²(1 + p/n). The second follows from E‖X(β̂ − β)‖² = σ² tr(H) = σ²p. The training error is therefore optimistic by 2σ²p/n, the correction behind Mallows' Cₚ and AIC.

**Random Gaussian design.** If the rows of X are drawn independently from N(0, Σ) and n > p + 1, the expected excess test error (beyond the noise σ²) has a closed form, which follows from the mean of the inverse Wishart distribution:

```math
\mathbb{E}\big[\text{test MSE}\big] - \sigma^2 = \frac{\sigma^2\, p}{n - p - 1}
```

A simulation with n = 50, p = 10 gave 0.2576 against the predicted 10/39 ≈ 0.2564. As p approaches n − 1, the excess error explodes: this is the peak of the "double descent" curve in the L6 layer.

### 6. Large samples and unequal variances

If (1/n)XᵀX converges to a positive definite matrix Σₓ and the errors are independent with finite variance, then β̂ is consistent and, by the central limit theorem, √n(β̂ − β) is approximately N(0, σ²Σₓ⁻¹). Normality of the errors is not needed for large-sample inference.

Under heteroscedasticity (unequal error variances), least squares remains consistent, but σ²(XᵀX)⁻¹ understates or overstates the uncertainty. The "sandwich" estimator, due to White, fixes this:

```math
\widehat{\mathop{\mathrm{Cov}}}(\hat{\boldsymbol\beta}) = (X^\top X)^{-1}\Big(\sum_i e_i^2\, \mathbf{x}_i\mathbf{x}_i^\top\Big)(X^\top X)^{-1}
```

This is the HC0 form; the variants HC1 to HC3 add small-sample corrections. In statsmodels, use `.fit(cov_type="HC3")`.

### 7. Sensitivity to errors in the data

Perturbation theory for least squares (Wedin; see Golub and Van Loan) shows that even an ideal solver's answer moves in proportion to κ(X) when the model fits closely, and in proportion to κ(X)² when the residual is large relative to the fit. Ill-conditioning is therefore a property of the problem, not only of the algorithm: better solvers avoid making it worse, but only better features (or regularization) make it better.

## [L4] At scale and in production

Fitting a linear model is cheap at almost any scale, using one pass of sufficient statistics or stochastic gradients. The hard production problems are elsewhere: numerical precision, preprocessing that differs between training and serving, and drift.

### Matching the method to the scale

| Regime | Approach | Memory per worker | Notes |
| --- | --- | --- | --- |
| Fits in RAM: up to \~10⁷ rows, \~10³ features | Dense QR or SVD (LAPACK, via scikit-learn or NumPy) | O(np) | Seconds to minutes on one machine |
| Huge n (10⁹ rows and more), p up to \~10⁴ | One pass of sufficient statistics: each shard computes its XᵀX and Xᵀy, the partial sums are added, then a p × p system is solved | O(p²) | Runs in SQL, Spark or MapReduce, or with the Rust accumulator above; center the features first |
| Huge n, where accuracy matters | Tall-skinny QR (TSQR): a QR factorization per block, then a QR of the stacked R factors | O(p²) | Keeps QR's stability, with little communication between machines |
| Huge, sparse p (10⁶+ features from text, IDs or crosses) | SGD, or iterative solvers (LSQR, conjugate gradient) on sparse matrices, with feature hashing | O(non-zeros) | Never forms a p × p matrix |
| Data arriving continuously | Recursive least squares or SGD | O(p²) or O(p) | A forgetting factor lets the model track drift |

### Precision: center before you sum

Accumulating XᵀX on raw features invites catastrophic cancellation whenever a feature's mean is large compared with its spread: timestamps, prices in raw units, sensor readings with an offset. A measured example with 10,000 rows of one feature with mean 10⁶ and standard deviation 1:

- κ(X) ≈ 10¹² with the ones column, and κ(XᵀX) ≈ 4 × 10²¹.
- The normal equations returned a slope of 3.00097, against the exact least-squares value of 2.99936.
- `np.linalg.lstsq` with its default settings returned 0.000002. Its cutoff treats singular values below about 2.2 × 10⁻¹² of the largest as zero, so it silently dropped a direction and returned a minimum-norm answer.
- QR, and every method after centering the feature, returned 2.99936.

The lesson is not "use a better solver" but "fix the problem's conditioning". Center (and preferably standardize) features, which costs one extra pass, or a single pass with streaming updates of means and co-moments. Accumulate in 64-bit floats even when data is stored as 32-bit. Use TSQR when centering is not enough.

### Learning online: recursive least squares

Recursive least squares (RLS) updates the exact solution one example at a time. It keeps P, a running estimate of (XᵀX)⁻¹, and updates it with the Sherman–Morrison formula in O(p²) per example:

```math
\mathbf{k}_t = \frac{P_{t-1}\mathbf{x}_t}{\lambda + \mathbf{x}_t^\top P_{t-1}\mathbf{x}_t}, \qquad \mathbf{w}_t = \mathbf{w}_{t-1} + \mathbf{k}_t\,(y_t - \mathbf{x}_t^\top \mathbf{w}_{t-1}), \qquad P_t = \frac{P_{t-1} - \mathbf{k}_t \mathbf{x}_t^\top P_{t-1}}{\lambda}
```

With λ = 1 and P₀ = δ⁻¹I for a small δ, RLS matches the batch solution: on 500 examples with 4 weights, it agreed with batch least squares to 6 × 10⁻¹⁰. A forgetting factor λ slightly below 1 down-weights old examples, so the model tracks slow drift. RLS is the simplest case of the Kalman filter.

### Serving

- **A prediction is a dot product:** p multiply-adds. A model with 100 features scores millions of rows per second on one core, and it can run anywhere: in SQL, in a browser, on a microcontroller, or in a Rust service.
- **The real model is the whole pipeline:** imputation, encoding, scaling and then the weights. *Training–serving skew*, where serving code preprocesses differently from training code, is the most common production failure. Ship the fitted pipeline as one artifact, and test parity: the same inputs must give the same outputs in both environments.
- **Fold the scaling into the weights** when you want serving to need only raw features:

```math
\hat{y} = b + \sum_j w_j \frac{x_j - \mu_j}{\sigma_j} = \Big(b - \sum_j \frac{w_j \mu_j}{\sigma_j}\Big) + \sum_j \frac{w_j}{\sigma_j}\, x_j
```

- **Version everything together:** the weights, the feature definitions, a pointer to the training-data snapshot, and the code commit. A JSON file of weights is often enough; ONNX or PMML help when other systems must load the model.

### Monitoring and retraining

- **Input drift:** compare feature distributions in live traffic with training data, for example with the population stability index or a Kolmogorov–Smirnov test.
- **Output drift:** watch the distribution of predictions.
- **Accuracy:** when true labels arrive (often with a delay), track RMSE over time windows, and check that 95% prediction intervals still cover about 95% of outcomes.
- **Coefficient stability:** large swings between retrains point to data problems or collinearity.
- **Retraining:** on a schedule or when drift triggers it. Backtest the candidate, run it in shadow mode next to the current model, and keep a one-step rollback.

## [L5] Architecture and trade-offs

In real systems, linear regression plays five roles: the baseline every model must beat, the production model where transparency, latency or regulation dominate, a component inside larger models, an analysis tool for experiments, and an estimator in control systems. Choosing it trades some accuracy for transparency, low cost and easy maintenance.

### Five roles in real systems

| Role | Examples | Why a linear model |
| --- | --- | --- |
| Baseline | Every new prediction project | Built in minutes and sets the bar. A complex model that cannot clearly beat it does not earn its extra cost |
| Production model | Insurance pricing with generalized linear models, demand baselines, regulated credit scorecards (their logistic cousin, 12.3) | Every prediction can be explained exactly; auditors can read the weights; microsecond latency; stable across retrains |
| Component of a larger model | The final layer of most neural networks, linear probes on embeddings, stacking meta-models, calibration layers | Cheap, convex and well understood, on top of features something else has learned |
| Experiment analysis | Regression adjustment of A/B tests using pre-experiment behavior (the CUPED technique), marketing mix models, effect estimates in economics | Reduces variance and gives interpretable effects with honest uncertainty |
| Control and sensing | Sensor calibration, Kalman filters, system identification | Closed-form, provably stable updates (see recursive least squares in the L4 layer) |

### Compared with the alternatives

| Property | Linear regression | Gradient-boosted trees | Neural networks |
| --- | --- | --- | --- |
| Accuracy on nonlinear tabular data | Low to medium; medium with good features | High; often the best for tabular data | Medium to high, with enough data and tuning |
| Accuracy on images, text, audio | Poor on raw inputs; good on top of learned embeddings | Poor on raw inputs | Best |
| Interpretability | Exact and global: the weights are the model | Partial: importances, SHAP values | Low without dedicated tools |
| Training cost | Seconds; closed form | Minutes to hours; tuning matters | Hours to weeks, usually on GPUs |
| Serving latency and cost | Microseconds: one dot product | Microseconds to milliseconds | Milliseconds and up, often on GPUs |
| Data needed | Little | Moderate | A lot |
| Outside the training range | Continues the trend, which may be right or badly wrong | Flat: repeats the edge values | Unpredictable |
| Behavior across retrains | Smooth and stable | Can shift | Can shift a lot |
| Operational burden | Low | Moderate | High |

### Decision guidance

- **Start linear.** Move to a more complex model only when its gain on held-out data justifies the added cost in latency, explainability and operations. Write that comparison down; it is the first thing a design review will ask for.
- **Decisions that must be explained** (credit, insurance, hiring, healthcare) favor linear models, generalized linear models, or monotonic constrained models, with each feature's effect documented (19.9, 19.10).
- **Strict latency budgets or edge devices** favor linear models; a 100-weight model fits in any device and any SQL engine.
- **Unstructured inputs** (text, images): a pretrained encoder followed by a linear head is often a strong, cheap design.
- **Hybrids** get both: a linear model for the explainable core plus a tree model fitted to its residuals, or tree models whose leaves hold linear models.
- **Build vs buy** hardly arises: every standard library implements linear regression well. Spend the effort on the feature pipeline, monitoring and governance.

### A reference architecture

![The pipeline travels with the weights, so serving matches training. Reference architecture · 5 stages and a retraining loop](images/2-the-pipeline-travels-with-the-weights.png)

*Reference architecture · 5 stages and a retraining loop*

The most important design decision is in the middle of the picture: the *fitted* preprocessing pipeline is stored in the registry with the weights and loaded by serving, so features are transformed exactly as in training. Most linear-model incidents in production are not modeling errors but mismatches between those two code paths.

### Anti-patterns

- Replacing a linear model with a deep network without first measuring both against the same held-out data.
- Shipping weights without the preprocessing that produced their inputs.
- Reading coefficients as causal effects to justify business decisions (12.16).
- Retraining automatically with no backtest, shadow period or rollback.
- Letting the feature list grow without review, until collinearity makes every coefficient meaningless.

## [L6] Frontier

Linear regression has become a research object again. With more features than examples, it reproduces deep learning's most puzzling behavior, good generalization after fitting noisy data perfectly; and transformers have been shown to learn to perform it inside their forward pass. This layer maps the main threads and their key papers.

### 1. More features than examples, and the algorithm's hidden choice

When p > n, infinitely many weight vectors fit the training data exactly. Gradient descent started from zero never leaves the row space of X, because every update has the form Xᵀ(…), and the only interpolating solution in that space is the one with minimum norm. So gradient descent converges to:

```math
\hat{\mathbf{w}}_{\text{min-norm}} = X^\top (X X^\top)^{-1}\mathbf{y} = X^{+}\mathbf{y} = \lim_{\lambda \to 0^+} (X^\top X + \lambda I)^{-1} X^\top \mathbf{y}
```

The loss does not pick this solution; the optimizer does. This *implicit bias* of the algorithm is a central theme in the theory of deep learning, and linear regression is where it can be seen exactly. The last expression shows the same estimator as the limit of ridge regression as the penalty vanishes, hence the name "ridgeless" regression.

### 2. Double descent

![Test error peaks where features equal training examples, then falls again. Simulation run for this chapter (double_descent.py): 10 Gaussian inputs, linear target, noise sd 0.5](images/3-test-error-peaks-where-features-equal.png)

*Simulation run for this chapter (double\_descent.py): 10 Gaussian inputs, linear target, noise sd 0.5*

The chart comes from a simulation run for this chapter. With 100 training examples, test error first follows the classical U-shape, reaching 0.284 at 40 features. It then explodes to about 92 at exactly 100 features, where the feature matrix is square and nearly singular, so tiny singular values amplify the noise (the σ²p/(n − p − 1) blow-up from the L4 layer). Beyond that point it falls again, settling near 0.37 between 1,000 and 10,000 features.

Two cautions. Whether the second descent beats the classical optimum depends on the problem; here it does not. And a well-chosen ridge penalty removes the peak entirely: in the same setup, the best of five penalty values gave a median test error of 0.09 at 100 features.

The phenomenon was documented across many models by [Belkin, Hsu, Ma and Mandal (PNAS, 2019)](https://arxiv.org/abs/1812.11118), who named the curve "double descent". [Hastie, Montanari, Rosset and Tibshirani (Annals of Statistics, 2022)](https://arxiv.org/abs/1903.08560) derived the exact limiting risk of ridgeless least squares when p and n grow together, for both linear and random-feature models.

### 3. Benign overfitting

[Bartlett, Long, Lugosi and Tsigler (PNAS, 2020)](https://arxiv.org/abs/1906.11300) characterized when the minimum-norm interpolator in Gaussian linear regression still predicts nearly optimally. Their condition is stated through two "effective ranks" of the feature covariance. In plain terms, there must be many directions that matter little for prediction, enough of them to absorb the noise harmlessly, so overparameterization is essential for this kind of benign overfitting.

### 4. Wide neural networks behave like linear models

[Jacot, Gabriel and Hongler (NeurIPS, 2018)](https://arxiv.org/abs/1806.07572) introduced the neural tangent kernel. In the infinite-width limit, training a network by gradient descent on squared error follows a linear differential equation, equivalent to kernel regression with a fixed kernel. In this "lazy" regime, the theory of this chapter describes neural networks directly. Its limit is that finite networks also *learn* their features, which no fixed-kernel model captures; that gap is an active research question.

### 5. Transformers learn linear regression in context

Given a prompt of (x, y) examples and a new x, can a transformer predict y without any weight update?

- [Garg, Tsipras, Liang and Valiant (NeurIPS, 2022)](https://arxiv.org/abs/2208.01066) trained standard transformers from scratch to do this for linear functions, matching the accuracy of least squares, and extended it to sparse linear functions, small neural networks and decision trees.
- [Akyürek, Schuurmans, Andreas, Ma and Zhou (ICLR, 2023)](https://arxiv.org/abs/2211.15661) proved by construction that transformers can implement gradient descent and closed-form ridge regression, and found that trained models match gradient descent, ridge or exact least squares depending on depth and noise.
- [von Oswald and colleagues (ICML, 2023)](https://arxiv.org/abs/2212.07677) showed that a single linear self-attention layer can perform one step of gradient descent on a regression loss, and that trained transformers often find exactly such weights.

Linear regression has become the standard test bed for understanding what large language models do when they "learn from the prompt".

### 6. Faster solvers through randomization

Exact methods cost O(np²). [Drineas, Mahoney, Muthukrishnan and Sarlós (Numerische Mathematik, 2011)](https://arxiv.org/abs/0710.1435) showed that mixing the rows with a randomized Hadamard transform and then sampling or projecting them gives a relative-error approximate solution faster than exact methods when n ≫ p. The idea, called sketching, now underpins randomized preconditioners for large least-squares problems.

### 7. Open problems

- **Inference after selection:** valid confidence intervals when the same data chose the features, especially when p is large.
- **Distribution shift:** guarantees when test inputs differ from training inputs.
- **Distribution-free uncertainty:** conformal prediction gives intervals with guaranteed average coverage under exchangeability, but coverage that holds for every individual input is impossible in general without assumptions.
- **When does the second descent win,** and how far do linear insights carry over to networks that learn their features?
- **From prediction to causation:** when a regression coefficient can be read as an effect (12.16).

## Summary

Linear regression fits the weighted sum of features that minimizes squared error. Its solution follows from calculus, geometry and probability alike, it is cheap at any scale, and its theory is complete enough to quantify exactly how much to trust it.

### Key results

- The best weights satisfy the normal equations XᵀXŵ = Xᵀy: the fitted values are the orthogonal projection of y onto the column space of X, and also the maximum-likelihood estimate under Gaussian noise.
- With one feature: slope = covariance / variance; the line passes through the point of means, and the residuals sum to zero.
- Solve with QR or SVD rather than an explicit inverse, because forming XᵀX squares the condition number.
- Gradient descent converges only if η < 2/λ\_max, at a speed set by the condition number, which is why features should be scaled.
- Under the classical assumptions, least squares is unbiased with covariance σ²(XᵀX)⁻¹ and is the best linear unbiased estimator (Gauss–Markov); s² = SSE/(n − p) estimates the noise without bias.
- Training error is optimistic by about 2σ²p/n; with Gaussian inputs, the excess test error is σ²p/(n − p − 1), which explodes as p approaches n.
- At scale, accumulate XᵀX and Xᵀy in one pass after centering the features; recursive least squares updates the fit online.
- In production, ship the fitted preprocessing pipeline with the weights, and monitor drift, residuals and interval coverage.
- With p > n, gradient descent finds the minimum-norm interpolator, whose test error traces the double-descent curve.

### Formula sheet

```math
\begin{aligned}
&\text{Model and loss:} && \hat{\mathbf{y}} = X\mathbf{w}, \qquad L(\mathbf{w}) = \tfrac{1}{n}\lVert \mathbf{y} - X\mathbf{w}\rVert^2 \\
&\text{Solution:} && X^\top X\hat{\mathbf{w}} = X^\top\mathbf{y}, \qquad \hat{\mathbf{w}} = X^{+}\mathbf{y} \\
&\text{One feature:} && \hat{w}_1 = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sum (x_i - \bar{x})^2}, \qquad \hat{w}_0 = \bar{y} - \hat{w}_1\bar{x} \\
&\text{Hat matrix:} && H = X(X^\top X)^{-1}X^\top, \qquad \mathop{\mathrm{tr}}(H) = p \\
&\text{Fit quality:} && R^2 = 1 - \text{SSE}/\text{SST} \\
&\text{Gradient step:} && \mathbf{w} \leftarrow \mathbf{w} - \tfrac{2\eta}{n} X^\top(X\mathbf{w} - \mathbf{y}), \qquad 0 \lt \eta \lt 2/\lambda_{\max}\big(\tfrac{2}{n}X^\top X\big) \\
&\text{Uncertainty:} && \mathop{\mathrm{Cov}}(\hat{\boldsymbol\beta}) = \sigma^2 (X^\top X)^{-1}, \qquad s^2 = \text{SSE}/(n - p) \\
&\text{Generalization:} && \mathbb{E}[\text{test MSE}] - \sigma^2 = \sigma^2 p/(n - p - 1) \quad \text{(Gaussian design)}
\end{aligned}
```

### Glossary

| Term | Meaning |
| --- | --- |
| Residual | The difference between an actual and a predicted value, e = y − ŷ |
| Least squares | Choosing weights to minimize the sum of squared residuals |
| Design matrix | The matrix of features, one row per example, with a column of ones for the intercept |
| Normal equations | XᵀXŵ = Xᵀy, the condition that the residual is perpendicular to every feature column |
| Hat matrix | The projection H that maps targets to fitted values |
| Leverage | The diagonal entry hᵢᵢ of H: how much an example pulls on its own fitted value |
| R² | The share of the target's variance the model explains |
| Condition number | κ, the ratio of the largest to the smallest singular value; large κ means numerical sensitivity and slow gradient descent |
| Multicollinearity | Strong correlation among features, which makes individual coefficients unstable |
| Heteroscedasticity | Error variance that changes across examples |
| BLUE | Best Linear Unbiased Estimator, the Gauss–Markov property of least squares |
| Sufficient statistics | Summaries (here XᵀX and Xᵀy) that contain everything needed to fit the model |
| Extrapolation | Predicting outside the range of the training data |
| Training–serving skew | Different preprocessing in production than in training |
| Implicit bias | The particular solution an optimization algorithm picks when many solutions fit equally well |
| Double descent | Test error that peaks where the number of parameters equals the number of examples, then falls again |

### Cheat sheet

| Question | Default answer |
| --- | --- |
| Which tool? | scikit-learn `LinearRegression` to predict; statsmodels `OLS` for standard errors and tests |
| Which solver? | QR or SVD; normal equations only for well-conditioned, centered data or streamed sums |
| What to do every time? | Split first, preprocess inside a pipeline, beat the mean baseline, inspect residual plots |
| Red flags? | VIF above 10, Cook's distance above 1, funnel-shaped residuals, test R² far below training R² |
| The model underfits? | Add transformed or interaction features; then try gradient-boosted trees |
| Coefficients are unstable? | Remove or combine correlated features; use ridge regression (12.2) |
| The data does not fit in memory? | Center, then accumulate XᵀX and Xᵀy in one pass, or use SGD |

## Exercises

Eighteen exercises, two to four per level. Do the ones at your level and one level above; answer sketches for selected exercises follow the list.

**L1: concepts**

1. Explain in your own words what a residual is, and give two reasons least squares squares it instead of using it as is.
2. Which of these can be fitted with linear regression after transforming the inputs or the target? (a) y = a + b·x²; (b) y = a·e^(bx) with y > 0; (c) y = a / (1 + e^(−b(x − c))).
3. A model predicts apartment prices with a slope of 3,000 per square meter. What does that number mean, and what does it *not* mean?

**L2: computing and coding**

4. By hand, fit a line to x = (0, 1, 2) and y = (1, 3, 7). Give the slope, the intercept, the residuals and R².
5. Using scikit-learn's built-in diabetes dataset (`load_diabetes`), fit a linear regression with an 80/20 split. Report test RMSE and R², compare them with the mean-only baseline, and repeat for five different random splits.
6. Show numerically that on the training set, R² equals the squared correlation between y and ŷ when the model has an intercept. Then drop the intercept and show that it no longer holds.

**L3: deriving and diagnosing**

7. Derive the normal equations from the gradient. Then prove that the residuals sum to zero whenever the model includes an intercept.
8. Prove that H is symmetric and idempotent, and that tr(H) = p.
9. For the worked example, compute the eigenvalues of the MSE's Hessian and the largest stable gradient-descent step. Confirm numerically that a step just above it diverges.
10. Implement Cook's distance and variance inflation factors from scratch in NumPy, and check them against statsmodels.

**L4: proving and engineering**

11. Prove the Gauss–Markov theorem without looking. Then show by simulation that ridge regression, which is biased, can have lower mean squared error than least squares.
12. Prove that E\[SSE\] = σ²(n − p).
13. Extend the Rust crate with a recursive-least-squares model, test it against the batch solution, and add streaming centering to the accumulator.

**L5: designing**

14. A marketplace needs daily price suggestions for 50 million listings, served at 20,000 requests per second with a p99 latency under 10 ms, and sellers must be able to see why a price was suggested. Propose the training method, serving architecture, monitoring, and the conditions under which you would replace the linear model.
15. Write a one-page decision memo for a regulated lender: linear model or gradient-boosted trees for predicting loss on defaulted loans?

**L6: researching**

16. Reproduce the double-descent chart. Add ridge regression with the penalty chosen on a validation set, show that the peak disappears, and explain the peak through the smallest singular value of the feature matrix.
17. Explain the two effective ranks of Bartlett et al. (2020) in your own words. Construct one covariance spectrum where interpolation is benign and one where it is not, and verify by simulation.
18. Following Garg et al. (2022), train a small transformer to perform in-context linear regression, and compare its predictions with least squares and ridge as the number of in-context examples grows.

### Answer sketches

**2.** (a) Yes: use x² as the feature. (b) Yes: log y = log a + bx is linear in the parameters log a and b. (c) No: b and c sit inside a nonlinear function, and no transformation of x or y alone makes the model linear in all its parameters.

**3.** On average in the data, apartments 1 m² larger cost about 3,000 more, holding the model's other features fixed. It does not mean that adding a square meter to an apartment would raise its price by 3,000 (that is a causal claim), and it says nothing about sizes outside the data's range.

**4.** x̄ = 1 and ȳ = 11/3; the sum of (x − x̄)(y − ȳ) is 6 and the sum of (x − x̄)² is 2, so the slope is 3 and the intercept is 11/3 − 3 = 2/3. The residuals are 1/3, −2/3 and 1/3 (summing to zero). SSE = 2/3 and SST = 56/3, so R² = 1 − 2/56 = 27/28 ≈ 0.964.

**5.** Over five splits run while writing this chapter, test R² ranged from 0.33 to 0.46 and test RMSE from 54 to 59, against a baseline RMSE of 72 to 75. Real data is noisy: an R² below 0.5 can still be a useful model.

**9.** The eigenvalues are about 0.338 and 23.66, so the step must stay below 2/23.66 ≈ 0.0845. A step of 0.09 makes the error along the steep direction grow by |1 − 0.09 × 23.66| ≈ 1.13 per step, so it diverges.

**14.** Listing features change slowly, so precompute: retrain daily from one pass of sufficient statistics over the warehouse (centered features, log-price target), score all 50 million listings in a batch job, and serve suggestions from a key-value store in well under a millisecond. Score new or edited listings with a small Rust service that loads the same pipeline and weights. Explain each suggestion with its per-feature contributions wⱼxⱼ. Monitor input drift, residuals against realized sale prices, and the coverage of prediction intervals. Replace or augment the model (for example with a tree model on the residuals) only when a backtest shows a material gain and explanations remain acceptable to sellers.

## Interview questions

Typical questions at each level, with the core of a strong answer. Interviewers usually care less about the formula than about whether you know when it breaks.

### L2: junior

**What assumptions does linear regression make?** For prediction: that a weighted sum of the chosen features captures the pattern, and that future data resembles the training data. For classical inference, add LINE: linearity, independent errors, normal errors (for small samples), equal variance; and no perfect collinearity. A strong answer separates the two lists.

**How do you include a categorical feature?** One-hot encode it, dropping one level when the model has an intercept to avoid perfect collinearity; each coefficient is then the difference from the reference level. For very many levels, consider grouping rare levels, hashing, or target encoding fitted on training folds only.

**What does R² measure, and can it be negative?** The share of the target's variance explained, compared with always predicting the mean. On training data with an intercept it lies between 0 and 1; on test data it is negative when the model does worse than the training mean.

### L3: mid-level

**Why not compute (XᵀX)⁻¹ directly?** Forming XᵀX squares the condition number, so ill-conditioned problems lose about twice as many digits. QR or SVD solve the same problem stably, and the SVD also handles rank-deficient X. An explicit inverse is never needed, only a solve.

**A coefficient flips sign when you add a feature. Why?** Usually the new feature is correlated with the old one, and the coefficient's meaning changed from "total association" to "association holding the new feature fixed". It can also signal multicollinearity. Check VIFs and standard errors, and avoid reading coefficients causally.

**Closed form or gradient descent?** Closed form (QR or SVD) for dense problems up to millions of rows and thousands of features: exact, no tuning. Gradient methods for huge or sparse data, streaming data, or when the linear model is part of a larger network. Mention that gradient descent needs scaled features, because its speed depends on the condition number.

**How do you detect and handle heteroscedasticity?** A funnel shape in residuals plotted against fitted values, or a formal test such as Breusch–Pagan. Remedies: transform the target (often a log), use weighted least squares, or keep the estimates and report robust (sandwich) standard errors.

### L4: senior

**State the Gauss–Markov theorem. What does it not say?** Under uncorrelated, equal-variance errors, least squares has the smallest variance among linear unbiased estimators. Proof idea: any other one is (XᵀX)⁻¹Xᵀy plus Dy with DX = 0, which adds σ²DDᵀ to the covariance. It does not say least squares minimizes mean squared error overall: biased estimators such as ridge can do better, and with correlated or unequal errors, generalized least squares wins.

**Fit a linear regression on 10 TB of data.** If p is modest, center the features, compute XᵀX and Xᵀy per shard in one pass (map), sum them (reduce), and solve a p × p system: cost O(np²) work and O(p²) memory per worker. Use TSQR if accuracy is a concern. If p is huge and sparse, use SGD or LSQR with feature hashing. Mention precision and validation on a held-out partition.

**How much worse should test error be than training error?** With fixed inputs, the expected training MSE is σ²(1 − p/n) and the expected error on new noise is σ²(1 + p/n), a gap of 2σ²p/n. With Gaussian random inputs, the excess test error is σ²p/(n − p − 1), which explodes near p = n. A strong answer connects this to adjusted R², AIC and double descent.

### L5: staff and architect

**Design a service that returns price predictions at 100,000 requests per second, retrained daily.** Precompute predictions in a daily batch where inputs change slowly, and serve them from a key-value store; score fresh inputs with a stateless service (Rust or a JIT-compiled runtime) that loads the pipeline and weights from a registry. Retrain from one pass of sufficient statistics; backtest, shadow-deploy and keep rollback. Monitor input drift, prediction drift, delayed-label residuals and interval coverage. Mention cost: a dot product per request is negligible, so the budget goes to features and data freshness.

**When would you replace a production linear model with gradient-boosted trees or a neural network?** When a fair backtest on the same held-out data shows a gain that matters to the business, and the costs are acceptable: latency, explainability for users and regulators, retraining stability, and operational load. Often the best first step is a hybrid: keep the linear core and model its residuals.

**How do you prevent training–serving skew?** One fitted pipeline artifact used in both training and serving, versioned with the weights; feature definitions in one place (often a feature store); parity tests that feed the same records to both paths and compare outputs; and monitoring that alerts when live feature distributions leave the training range.

## Further reading

One recommendation per need, ordered by level. The papers behind the L6 layer are linked in that section.

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James, Witten, Hastie, Tibshirani and Taylor, [*An Introduction to Statistical Learning, with Applications in Python*](https://statlearning.com), chapter 3 | The gentlest rigorous introduction, with Python labs; free PDF from the authors |
| L2–L3 | Gelman, Hill and Vehtari, [*Regression and Other Stories*](https://avehtari.github.io/ROS-Examples) | Applied regression done well: interpretation, uncertainty, simulation, and caution about causal claims |
| L3 | Strang, *Introduction to Linear Algebra*, the chapter on orthogonality | The geometry of projections and least squares, beautifully explained |
| L3–L4 | Hastie, Tibshirani and Friedman, [*The Elements of Statistical Learning*](https://web.stanford.edu/~hastie/ElemStatLearn/), chapter 3 | The deeper statistical treatment of linear methods; free PDF from the authors |
| L3–L4 | Murphy, [*Probabilistic Machine Learning: An Introduction*](https://probml.github.io/pml-book/book1.html), chapter 11 | The probabilistic and Bayesian view, with Python code |
| L4 | Golub and Van Loan, *Matrix Computations*, chapter 5 | Least-squares algorithms, their costs and their perturbation theory |
| L4 | Seber and Lee, *Linear Regression Analysis* | Classical theory and proofs, including inference and diagnostics |
| L5 | Huyen, *Designing Machine Learning Systems* | Production concerns: features, deployment, monitoring, retraining |
| L6 | The papers linked in the Frontier layer | Overparameterization, double descent, benign overfitting, in-context learning, sketching |

**Companion code.** Every listing in this chapter, plus the simulations behind its numbers (conditioning, double descent), is in the chapter's [code bundle](code/): a `python/` folder and two Rust crates (`linreg-rs`, and `linreg-ext` for the rayon and linfa examples).

---

[Contents](../../README.md) · [Part XII](../README.md) · [12.2 Regularization →](../02-regularization/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
