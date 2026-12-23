# 1.9 Optimization

[Contents](../README.md) · [Part I](README.md) · [← 1.8 Statistics and inference](08-statistics-and-inference.md) · [1.10 Information theory →](10-information-theory.md) · [Code](code/)

Training a model means finding parameters that make a loss small, and nearly all of modern ML runs on one idea: follow the gradient downhill. Chapter [1.4](04-calculus.md) introduced gradient descent on a single variable and chapter [1.6](06-automatic-differentiation.md) showed how to get gradients cheaply. This chapter explains why plain gradient descent can be painfully slow, and how momentum, second-order information and adaptive step sizes fix that. It covers what changes when gradients are noisy, how constraints are handled, what can and cannot be proved about convergence, and how optimizers behave at the scale of today's models. Every method is implemented and measured, in Python and in Rust.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | Big idea, convexity and conditioning | Explain what an optimizer does, choose a sane learning rate, and recognize ill-conditioning and why feature scaling matters |
| L3 | + Gradient methods, second-order methods and constraints, Python | Use and tune momentum, SGD and Adam; know when Newton or L-BFGS is the right tool; solve constrained problems with Lagrange multipliers and projection |
| L4 | + Theory, Rust | State and use the convergence rates and lower bounds for convex, stochastic and nonconvex problems; apply duality; implement optimizers with line search and L-BFGS |
| L5 | + Architecture | Budget optimizer memory, train with large batches, set warmup and decay schedules, clip gradients, and search hyperparameters efficiently |
| L6 | + Research frontier | Discuss the implicit bias of gradient methods, the edge of stability, the geometry of deep-network loss landscapes and recent optimizers |

Prerequisites: chapters [1.4](04-calculus.md) and [1.5](05-matrix-calculus.md) (gradients and Hessians) for L2 and L3; chapter [1.3](03-linear-algebra-in-depth.md) (eigenvalues) for the conditioning arguments; chapter [1.7](07-probability.md) (expectations) for stochastic methods in L4.

## [L2] The big idea: training is minimization

A model with parameters θ is trained by minimizing an average loss over the training data, usually plus a regularization term:

```math
\min_{\theta}\; L(\theta) = \frac{1}{n}\sum_{i=1}^{n} \ell\big(f(x_i;\theta),\, y_i\big) + R(\theta)
```

Picture L as a landscape over parameter space, with billions of dimensions for a large model. The negative gradient −∇L(θ) points in the direction of steepest descent, and *gradient descent* takes a step of size η, the *learning rate*, in that direction:

```math
\theta_{t+1} = \theta_t - \eta\, \nabla L(\theta_t)
```

The learning rate is the single most important setting. Too small, and training crawls. Too large, and it overshoots and diverges. Chapter [1.4](04-calculus.md) found the limit in one dimension, η < 2/f″. In many dimensions the curvature differs by direction, and the limit is set by the sharpest one: η < 2/λ\_max, the largest eigenvalue of the Hessian.

Three questions organize the rest of the chapter. How fast does descent converge, and what slows it down? What happens when each gradient is computed on a small random batch, so it is noisy? And what can be said when the landscape is not a bowl but the tangled surface of a deep network?

One twist is specific to machine learning. The goal is not the minimum of the training loss but good performance on new data, so optimizing far past the statistical precision of the data buys nothing. In the Python layer, stochastic gradient runs that ended between 7 × 10⁻⁴ and 2.4 × 10⁻² above the optimal training loss all reached test accuracies between 87.8% and 89.0%, against 89.15% for the exact optimum. Bottou and Bousquet (2008) made this trade-off precise for large-scale learning. Cheap, imprecise steps on more data beat precise optimization on less.

## [L2] Convexity, smoothness and conditioning

### Convex problems are easy

A function is *convex* if the chord between any two points on its graph lies above the graph:

```math
f\big(\lambda x + (1-\lambda) y\big) \le \lambda f(x) + (1-\lambda) f(y) \quad \text{for all } x, y \text{ and } \lambda \in [0, 1]
```

Equivalently, every tangent plane lies below the graph, or, for twice-differentiable f, the Hessian is positive semidefinite everywhere. The payoff is decisive: every local minimum of a convex function is global, and a zero gradient certifies optimality. Least squares, ridge regression, logistic and softmax regression, support vector machines and the lasso are all convex. Neural networks, matrix factorization and k-means are not. For those, gradient methods find *some* low point, and much of the L6 layer is about why that works so well in practice.

### Smoothness, strong convexity and the condition number

Two constants describe the shape of the bowl. f is *L-smooth* if its gradient changes no faster than L, ‖∇f(x) − ∇f(y)‖ ≤ L‖x − y‖, which for twice-differentiable f means every Hessian eigenvalue is at most L. f is *μ-strongly convex* if every eigenvalue is at least μ > 0. Smoothness limits the step size: η = 1/L is always safe, and η ≥ 2/L can diverge. Strong convexity guarantees a unique minimum and steady progress towards it. Their ratio, the *condition number* κ = L/μ, measures how elongated the bowl is, and it decides the speed of gradient descent:

| Condition number κ | 10 | 100 | 1,000 | 10,000 |
| --- | --- | --- | --- | --- |
| Gradient-descent iterations to shrink f by 10¹⁰ | 58 | 576 | 5,757 | 57,565 |

The count grows in proportion to κ, exactly as the theory predicts (L4). The reason is geometric. In a long narrow valley the gradient points mostly across the valley, towards the steep walls, and only slightly along it, towards the minimum. A step large enough to make progress along the valley would overshoot across it, so the iterates zig-zag.

### Why feature scaling matters

For a linear model with squared or logistic loss, the Hessian is a weighted version of XᵀX/n, so its conditioning comes from the features. Features measured in very different units (metres and millimetres, raw counts next to fractions) give a badly conditioned problem. In the Python layer, dividing 5 of 20 features by 100 raises the condition number of XᵀX/n from 16 to 145,389. The model class is unchanged, since the weights can simply be 100 times larger, but the best gradient-descent run is then still 0.107 above the optimum after 2,000 steps. Standardizing each feature to mean 0 and variance 1 is the cheapest optimization trick there is. Adaptive methods such as Adam (L3) do a version of it automatically.

## [L3] Gradient methods in practice

### Momentum

The zig-zag of the L2 layer suggests the fix: remember the previous step. *Heavy-ball momentum* (Polyak, 1964) adds a fraction β of the last displacement to each step:

```math
\theta_{t+1} = \theta_t - \eta\,\nabla L(\theta_t) + \beta\,(\theta_t - \theta_{t-1})
```

Along the valley, successive gradients agree, so the steps build up speed. Across the valley they alternate in sign, so they cancel. *Nesterov's method* evaluates the gradient at the look-ahead point θₜ + β(θₜ − θₜ₋₁) instead, which makes it provably optimal among first-order methods (L4). With parameters tuned to the curvature, both need iterations in proportion to √κ rather than κ:

![Momentum reaches the minimum in the time gradient descent spends zig-zagging. ch1_9_optimization.py, section 1 · ch1_9_paths.csv · contours are f = 0.5, 2, 5, 10, 20, 32](images/09-1-momentum-reaches-the-minimum-in-the.png)

*ch1\_9\_optimization.py, section 1 · ch1\_9\_paths.csv · contours are f = 0.5, 2, 5, 10, 20, 32*

| Condition number κ | 10 | 100 | 1,000 | 10,000 |
| --- | --- | --- | --- | --- |
| Gradient descent | 58 | 576 | 5,757 | 57,565 |
| Heavy-ball momentum | 23 | 83 | 282 | 953 |
| Nesterov | 34 | 112 | 327 | 919 |

At κ = 10,000, momentum is 60 times faster than gradient descent, for the cost of one extra vector of memory. In deep learning the curvature is unknown and changing, so momentum is used with a fixed β, almost always 0.9, and a tuned learning rate. *SGD with momentum* remains a standard optimizer for convolutional networks.

### Stochastic gradients

A full gradient needs a pass over all n training examples. A *mini-batch* gradient over B random examples is an unbiased estimate of it, with variance shrinking like 1/B. *Stochastic gradient descent* (SGD) follows these noisy estimates. Each step is far cheaper, and on large datasets far more steps fit in the same budget. The noise has two consequences, both visible in the Python layer's runs over 20 epochs of a logistic regression:

- **With a constant step size, SGD does not converge.** It settles into a cloud around the optimum whose size is proportional to the step size: a gap of 2.0 × 10⁻² with batch size 1. Decaying the step size, ηₜ ∝ 1/t here, shrinks the cloud and reduced the gap to 6.8 × 10⁻⁴ with the same number of gradient evaluations.
- **Batch size trades noise for parallelism.** Larger batches give cleaner gradients and use hardware better, but fewer updates per epoch. Batch size 100 reached a gap of 8.9 × 10⁻³ in 400 updates; the full batch, 2,000, managed only 1.8 × 10⁻² in its 20 updates.

Large models are trained with a *learning-rate schedule*: a short linear *warmup* from near zero, which avoids instability while the optimizer state is still uninformative, followed by a decay, commonly cosine or linear, to a small final value (L5).

### Adaptive methods: Adam and AdamW

Features, layers and parameters differ in scale, so one learning rate cannot suit all of them. *Adaptive methods* give each coordinate its own step size, based on the history of its gradients. AdaGrad divides by the root of the sum of squared past gradients, and RMSProp by a moving average of them. *Adam* (Kingma and Ba, 2015) adds momentum and corrects both averages for their initialization at zero:

```math
m_t = \beta_1 m_{t-1} + (1-\beta_1) g_t, \quad v_t = \beta_2 v_{t-1} + (1-\beta_2) g_t^2, \quad \theta_{t+1} = \theta_t - \eta\,\frac{m_t/(1-\beta_1^t)}{\sqrt{v_t/(1-\beta_2^t)} + \epsilon}
```

The defaults β₁ = 0.9, β₂ = 0.999 and ε = 10⁻⁸ work across a remarkable range of problems. Because each coordinate's step is normalized by its own gradient scale, Adam is nearly insensitive to how features are scaled. On the badly scaled logistic regression of the L2 layer, its best run after 2,000 steps was 3.1 × 10⁻⁹ from the optimum, against 0.107 for the best gradient-descent run.

Two refinements matter in practice. First, an L2 penalty added to the loss is *not* the same as weight decay under Adam, because the penalty's gradient is divided by √v like everything else. *AdamW* (Loshchilov and Hutter, 2019) applies the decay separately, θ ← θ − ηλθ, and is the default optimizer for transformers. Second, Adam is not universally better. Well-tuned SGD with momentum still matches or beats it on some vision tasks. Adam can fail to converge on contrived convex problems, which motivated variants such as AMSGrad (Reddi and colleagues, 2018). And Adam keeps two extra numbers per parameter, which at scale is a memory problem (L5).

## [L3] Second-order methods and constraints

### Newton's method

Gradient descent uses only the slope. *Newton's method* also uses the curvature: it jumps to the minimum of the local quadratic model,

```math
\theta_{t+1} = \theta_t - H(\theta_t)^{-1}\,\nabla L(\theta_t)
```

where H is the Hessian. It is unaffected by rescaling or rotating the parameters, so ill-conditioning does not slow it down. Near the optimum it converges *quadratically*: the number of correct digits roughly doubles at each step. On the logistic regression of the Python layer it reached the optimum to 10⁻¹⁰ in 7 iterations, against 992 for gradient descent and 168 for Nesterov momentum.

The price is the Hessian. Forming it costs O(nd²) and solving with it O(d³), and storing it takes d² numbers: 10¹⁸ for a billion-parameter model. Newton's method also needs a positive definite Hessian. On a nonconvex function it is attracted to saddle points as readily as to minima, so practical versions add a line search, a trust region, or the damping of Levenberg–Marquardt, which blends Newton with gradient descent.

### Quasi-Newton methods

*Quasi-Newton* methods learn an approximation of the inverse Hessian from the gradients they have already computed. Each step contributes a pair s = θₜ₊₁ − θₜ and y = ∇L(θₜ₊₁) − ∇L(θₜ), and the update makes the approximation satisfy the *secant condition* H s = y. BFGS keeps a dense d × d matrix. *L-BFGS* keeps only the last m pairs, typically 5 to 20, and applies the implied inverse Hessian with a short two-loop recursion in O(md) time and memory. On the same logistic regression, SciPy's L-BFGS needed 31 iterations and 5.7 to 9.0 ms, against 1.4 to 2.4 ms for Newton's 7 iterations and 59 to 97 ms for gradient descent. L-BFGS is the default for smooth, deterministic problems of moderate size; scikit-learn uses it for logistic regression. It needs consistent gradients, though: the noise of mini-batch gradients corrupts the curvature pairs, which is one reason deep learning stays with first-order methods. Between the two sit *Hessian-free* methods, which solve the Newton system by conjugate gradients using only Hessian–vector products (chapter [1.6](06-automatic-differentiation.md)), and the Gauss–Newton and natural-gradient methods built on the Fisher matrix of chapter [1.8](08-statistics-and-inference.md).

### Equality constraints and Lagrange multipliers

To minimize f(x) subject to equality constraints Ax = b, form the *Lagrangian* ℒ(x, ν) = f(x) + νᵀ(Ax − b) and set its gradient to zero. The condition ∇f(x) = −Aᵀν says that at the optimum the gradient of f is perpendicular to the constraint surface: no feasible direction decreases f. The multiplier ν measures how much the optimal value would change if the constraint were relaxed.

A classic example is the minimum-variance portfolio: minimize ½xᵀQx for an asset covariance matrix Q, subject to weights summing to 1. Stationarity gives Qx = ν**1**, so x = Q⁻¹**1**/(**1**ᵀQ⁻¹**1**). For the five simulated assets of the Python layer the weights are (−0.064, 0.385, 0.465, 0.141, 0.073), with multiplier 1.0103. One weight is negative, a short position.

### Inequality constraints: KKT and projection

For constraints gᵢ(x) ≤ 0, the *Karush–Kuhn–Tucker (KKT) conditions* generalize the Lagrange condition:

| Condition | Statement |
| --- | --- |
| Stationarity | ∇f(x) + Σ λᵢ ∇gᵢ(x) + Aᵀν = 0 |
| Primal feasibility | gᵢ(x) ≤ 0 and Ax = b |
| Dual feasibility | λᵢ ≥ 0 |
| Complementary slackness | λᵢ gᵢ(x) = 0: a constraint that is not tight has a zero multiplier |

For convex problems that have a strictly feasible point (Slater's condition), the KKT conditions are necessary and sufficient for optimality. Forbidding short positions (x ≥ 0) changes the portfolio to (0, 0.325, 0.419, 0.135, 0.120). The KKT conditions can be read off the solution. On the four assets held, the gradient Qx is the same, 1.0211, which is the multiplier of the budget constraint. On the asset dropped, it is 1.1895, larger, so moving weight to it would only increase the variance.

That solution came from *projected gradient descent*: take a gradient step, then project back onto the feasible set, x ← Π(x − η∇f(x)). It is practical whenever the projection is cheap. Projection onto a box clips the coordinates, onto a ball rescales the vector, and onto the probability simplex takes one sort. The result matches SciPy's SLSQP solver to 10⁻¹⁰. The same idea handles nonsmooth regularizers. *Proximal gradient* methods replace the projection with a proximal step, which for the lasso's L1 penalty is soft-thresholding (ISTA, and its accelerated version FISTA).

## [L3] Python: every method, measured

The script implements gradient descent, heavy-ball and Nesterov momentum, Newton's method, SGD and Adam from scratch, with SciPy's L-BFGS and SLSQP as references. It measures each on the problems used in this chapter: quadratics of increasing condition number, an L2-regularized logistic regression with correlated features (n = 2,000, d = 20), the same data with badly scaled features, a constrained portfolio problem, and two problems with many solutions for the L6 layer. It runs in about four seconds.

```python
"""Chapter 1.9 Optimization: gradient methods, momentum, Newton, quasi-Newton, Adam, constraints, implicit bias.

Run:  python3 ch1_9_optimization.py
Tested with Python 3.15.2, NumPy 2.5.5 and SciPy 1.18.1.
"""
import math
import time

import numpy as np
from scipy import optimize

rng = np.random.default_rng(9)

# --- 1. Ill-conditioning: gradient descent vs momentum on a quadratic ---------------------
def iterations_to(tol, step, x0, max_iter=100_000):
    x, prev, f0 = x0.copy(), x0.copy(), None
    for k in range(max_iter):
        f = 0.5 * x @ (A * x)
        f0 = f if f0 is None else f0
        if f <= tol * f0:
            return k
        x, prev = step(x, prev), x
    return max_iter


print("1. f(x) = 1/2 x^T A x with eigenvalues 1 and kappa: iterations until f falls below 1e-10 f(x0)")
print("   kappa   GD (eta = 2/(L+mu))   heavy ball   Nesterov   theory GD   theory accelerated")
for kappa in [10, 100, 1_000, 10_000]:
    A = np.array([1.0, float(kappa)])                       # diagonal of A
    L, mu = A.max(), A.min()
    eta_gd = 2 / (L + mu)
    eta_hb, beta_hb = 4 / (math.sqrt(L) + math.sqrt(mu)) ** 2, ((math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)) ** 2
    beta_n = (math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)
    gd = lambda x, p: x - eta_gd * A * x                     # noqa: E731
    hb = lambda x, p: x - eta_hb * A * x + beta_hb * (x - p)  # noqa: E731

    def nesterov(x, p):
        y = x + beta_n * (x - p)
        return y - (1 / L) * A * y

    x0 = np.array([1.0, 1.0])
    # f shrinks by rate^2 per step when x shrinks by rate, so k ~ ln(1e10) / (2 ln(1/rate))
    t_gd = math.log(1e10) / (2 * -math.log((kappa - 1) / (kappa + 1)))
    t_acc = math.log(1e10) / (2 * -math.log((math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)))
    print(f"   {kappa:6,d}   {iterations_to(1e-10, gd, x0):19,d}   {iterations_to(1e-10, hb, x0):10,d}   "
          f"{iterations_to(1e-10, nesterov, x0):8,d}   {t_gd:9,.0f}   {t_acc:18,.0f}")

# trajectories for the chapter's chart: kappa = 10, start (-8, 2)
A = np.array([1.0, 10.0])
L, mu, kappa = 10.0, 1.0, 10.0
eta_gd = 2 / (L + mu)
eta_hb, beta_hb = 4 / (math.sqrt(L) + math.sqrt(mu)) ** 2, ((math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)) ** 2
with open("ch1_9_paths.csv", "w") as fh:
    fh.write("method,k,x,y\n")
    for name, step in [("gd", lambda x, p: x - eta_gd * A * x),
                       ("momentum", lambda x, p: x - eta_hb * A * x + beta_hb * (x - p))]:
        x, prev = np.array([-8.0, 2.0]), np.array([-8.0, 2.0])
        for k in range(16):
            fh.write(f"{name},{k},{x[0]:.4f},{x[1]:.4f}\n")
            x, prev = step(x, prev), x
print("   (paths for kappa = 10 written to ch1_9_paths.csv)")

# --- 2. Logistic regression: first-order vs second-order methods --------------------------
n, d, lam = 2_000, 20, 1e-3
C = 0.6 ** np.abs(np.subtract.outer(np.arange(d), np.arange(d)))   # correlated features
X = rng.multivariate_normal(np.zeros(d), C, size=n)
w_star_true = rng.normal(size=d)
y = (rng.random(n) < 1 / (1 + np.exp(-X @ w_star_true))).astype(float)


def loss(w):
    z = X @ w
    return np.mean(np.logaddexp(0, z) - y * z) + 0.5 * lam * w @ w


def grad(w):
    p = 1 / (1 + np.exp(-(X @ w)))
    return X.T @ (p - y) / n + lam * w


def hess(w):
    p = 1 / (1 + np.exp(-(X @ w)))
    return (X.T * (p * (1 - p))) @ X / n + lam * np.eye(d)


w_opt = optimize.minimize(loss, np.zeros(d), jac=grad, hess=hess, method="trust-exact", tol=1e-14).x
f_opt = loss(w_opt)
L_lr = np.linalg.eigvalsh(X.T @ X / n).max() / 4 + lam     # smoothness constant of the logistic loss


def run(update, tol=1e-10, max_iter=50_000):
    w, prev, t0 = np.zeros(d), np.zeros(d), time.perf_counter()
    for k in range(max_iter):
        if loss(w) - f_opt < tol:
            return k, time.perf_counter() - t0
        w, prev = update(w, prev), w
    return max_iter, time.perf_counter() - t0


beta = 0.9
results = {
    "gradient descent (1/L)": run(lambda w, p: w - grad(w) / L_lr),
    "Nesterov momentum": run(lambda w, p: (lambda v: v - grad(v) / L_lr)(w + beta * (w - p))),
    "Newton's method": run(lambda w, p: w - np.linalg.solve(hess(w), grad(w))),
}
t0 = time.perf_counter()
lb = optimize.minimize(loss, np.zeros(d), jac=grad, method="L-BFGS-B", options={"ftol": 1e-15, "gtol": 1e-12})
results["L-BFGS (SciPy)"] = (lb.nit, time.perf_counter() - t0)
print(f"\n2. L2-regularized logistic regression, n = {n}, d = {d}: iterations until f - f* < 1e-10")
print(f"   condition number of the Hessian at the optimum: {np.linalg.cond(hess(w_opt)):.0f}")
for name, (its, secs) in results.items():
    print(f"   {name:<24} {its:6,d} iterations, {secs * 1e3:8.1f} ms")
print(f"   L-BFGS final gap {loss(lb.x) - f_opt:.1e}")

# --- 3. Stochastic gradient descent: batch size, step size and the noise floor -----------
Xt = rng.multivariate_normal(np.zeros(d), C, size=n)
yt = (rng.random(n) < 1 / (1 + np.exp(-Xt @ w_star_true))).astype(float)


def sgd(batch, epochs, lr0, decay):
    w = np.zeros(d)
    steps = epochs * n // batch
    for t in range(steps):
        idx = rng.integers(0, n, batch)
        p = 1 / (1 + np.exp(-(X[idx] @ w)))
        g = X[idx].T @ (p - y[idx]) / batch + lam * w
        lr = lr0 / (1 + t / (n / batch)) if decay else lr0
        w -= lr * g
    acc = np.mean(((Xt @ w) > 0) == (yt > 0.5))
    return loss(w) - f_opt, acc, steps


print("\n3. SGD on the same problem, 20 epochs (same number of gradient evaluations per row)")
print("   batch   step size        updates   f - f*      test accuracy")
for batch, lr0, decay in [(1, 0.05, False), (1, 0.05, True), (10, 0.5, False), (10, 0.5, True),
                          (100, 2.0, False), (2_000, 2.0, False)]:
    gap, acc, steps = sgd(batch, 20, lr0, decay)
    print(f"   {batch:5,d}   {lr0:4.2f} {'decaying' if decay else 'constant'}  {steps:9,d}   {gap:.2e}    {acc:.4f}")
print(f"   (optimal model's test accuracy {np.mean(((Xt @ w_opt) > 0) == (yt > 0.5)):.4f})")

# --- 4. Badly scaled features: gradient descent vs Adam -----------------------------------
scale = np.ones(d)
scale[:5] = 100.0                                         # five features in different units
Xs = X / scale                                            # same model, features rescaled


def loss_s(w):
    z = Xs @ w
    return np.mean(np.logaddexp(0, z) - y * z)


def grad_s(w):
    p = 1 / (1 + np.exp(-(Xs @ w)))
    return Xs.T @ (p - y) / n


f_s = optimize.minimize(loss_s, np.zeros(d), jac=grad_s, method="L-BFGS-B",
                        options={"ftol": 1e-15, "gtol": 1e-12, "maxiter": 100_000}).fun


def gd_s(lr, steps=2_000):
    w = np.zeros(d)
    for _ in range(steps):
        w -= lr * grad_s(w)
    return loss_s(w) - f_s


def adam_s(lr, steps=2_000, b1=0.9, b2=0.999, eps=1e-8):
    w, m, v = np.zeros(d), np.zeros(d), np.zeros(d)
    for t in range(1, steps + 1):
        g = grad_s(w)
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        w -= lr * (m / (1 - b1**t)) / (np.sqrt(v / (1 - b2**t)) + eps)
    return loss_s(w) - f_s


print("\n4. Five features divided by 100: loss gap after 2,000 steps, best of several step sizes")
gd_best = min((gd_s(lr), lr) for lr in [0.1, 0.3, 1.0, 3.0, 10.0])
adam_best = min((adam_s(lr), lr) for lr in [0.01, 0.03, 0.1, 0.3, 1.0])
print(f"   condition number of X^T X / n: original {np.linalg.cond(X.T @ X / n):.0f}, rescaled {np.linalg.cond(Xs.T @ Xs / n):,.0f}")
print(f"   gradient descent: best step {gd_best[1]}, gap {gd_best[0]:.2e}")
print(f"   Adam:             best step {adam_best[1]}, gap {adam_best[0]:.2e}")

# --- 5. Constraints: Lagrange multipliers, KKT and projected gradient ---------------------
k_assets = 5
B = rng.normal(size=(k_assets, k_assets))
Q = B @ B.T + 0.5 * np.eye(k_assets)                      # covariance of 5 assets
ones = np.ones(k_assets)
# minimize 1/2 x^T Q x subject to sum(x) = 1: stationarity Qx = nu 1 gives x = Q^-1 1 / (1^T Q^-1 1)
x_eq = np.linalg.solve(Q, ones)
x_eq /= ones @ x_eq
nu = (Q @ x_eq)[0]
print("\n5. Minimum-variance weights, 5 assets, weights summing to 1")
print(f"   equality only (Lagrange): x = {np.round(x_eq, 4)}, multiplier {nu:.4f}, "
      f"stationarity residual {np.abs(Q @ x_eq - nu).max():.1e}")


def project_simplex(v):
    """Euclidean projection onto {x >= 0, sum x = 1} (sort-based algorithm)."""
    u = np.sort(v)[::-1]
    css = np.cumsum(u)
    r = np.nonzero(u * np.arange(1, len(v) + 1) > css - 1)[0][-1]
    theta = (css[r] - 1) / (r + 1)
    return np.maximum(v - theta, 0)


x = ones / k_assets
eta = 1 / np.linalg.eigvalsh(Q).max()
for _ in range(20_000):
    x = project_simplex(x - eta * Q @ x)
g = Q @ x
support = x > 1e-9
lam_kkt = g[support].mean()
print(f"   with x >= 0 (projected gradient): x = {np.round(x, 4)}")
print(f"   KKT check: gradient on the support {np.round(g[support], 4)} (all equal to the multiplier {lam_kkt:.4f}), "
      f"off the support {np.round(g[~support], 4)} (all >= it)")
ref = optimize.minimize(lambda z: 0.5 * z @ Q @ z, ones / k_assets, jac=lambda z: Q @ z, method="SLSQP",
                        bounds=[(0, None)] * k_assets, constraints=[{"type": "eq", "fun": lambda z: z.sum() - 1}],
                        options={"ftol": 1e-14})
print(f"   SLSQP reference: max difference {np.abs(ref.x - x).max():.1e}")

# --- 6. Implicit bias: where gradient descent ends up when many solutions exist -----------
m_rows, d_cols = 20, 100
Xu = rng.normal(size=(m_rows, d_cols))
yu = rng.normal(size=m_rows)
w_min_norm = np.linalg.pinv(Xu) @ yu
step = 1 / np.linalg.eigvalsh(Xu @ Xu.T).max()
results6 = []
for label, w in [("from zero", np.zeros(d_cols)), ("from a random start", rng.normal(size=d_cols))]:
    for _ in range(20_000):
        w = w - step * Xu.T @ (Xu @ w - yu)
    results6.append((label, np.abs(Xu @ w - yu).max(), np.linalg.norm(w), np.linalg.norm(w - w_min_norm)))
print(f"\n6. Underdetermined least squares, {m_rows} equations, {d_cols} unknowns; minimum-norm solution has norm "
      f"{np.linalg.norm(w_min_norm):.4f}")
for label, resid, norm, dist in results6:
    print(f"   GD {label:<20} residual {resid:.1e}, norm {norm:.4f}, distance to the minimum-norm solution {dist:.1e}")

# separable data, logistic loss without regularization: the direction of w tends to the max-margin direction
pts = rng.normal(size=(60, 2))
w_sep = np.array([1.0, 2.0])
labels = np.sign(pts @ w_sep)
pts += 0.3 * labels[:, None] * w_sep / np.linalg.norm(w_sep)   # open a margin
svm = optimize.minimize(lambda w: 0.5 * w @ w, np.ones(2), jac=lambda w: w, method="SLSQP",
                        constraints=[{"type": "ineq", "fun": lambda w: labels * (pts @ w) - 1}], options={"ftol": 1e-14})
u_svm = svm.x / np.linalg.norm(svm.x)
w = np.zeros(2)
checkpoints = {10, 100, 1_000, 10_000, 100_000}
print("   separable data, unregularized logistic loss: angle between GD's w and the max-margin direction")
for t in range(1, 100_001):
    z = labels * (pts @ w)
    w -= 1.0 * -(pts * (labels / (1 + np.exp(z)))[:, None]).mean(axis=0)
    if t in checkpoints:
        ang = math.degrees(math.acos(min(1.0, w @ u_svm / np.linalg.norm(w))))
        print(f"   after {t:7,d} steps: |w| = {np.linalg.norm(w):7.2f}, angle {ang:.3f} degrees")
```

Output:

```text
1. f(x) = 1/2 x^T A x with eigenvalues 1 and kappa: iterations until f falls below 1e-10 f(x0)
   kappa   GD (eta = 2/(L+mu))   heavy ball   Nesterov   theory GD   theory accelerated
       10                    58           23         34          57                   18
      100                   576           83        112         576                   57
    1,000                 5,757          282        327       5,756                  182
   10,000                57,565          953        919      57,565                  576
   (paths for kappa = 10 written to ch1_9_paths.csv)

2. L2-regularized logistic regression, n = 2000, d = 20: iterations until f - f* < 1e-10
   condition number of the Hessian at the optimum: 30
   gradient descent (1/L)      992 iterations,     97.4 ms
   Nesterov momentum           168 iterations,     17.0 ms
   Newton's method               7 iterations,      2.4 ms
   L-BFGS (SciPy)               31 iterations,      5.7 ms
   L-BFGS final gap 1.1e-16

3. SGD on the same problem, 20 epochs (same number of gradient evaluations per row)
   batch   step size        updates   f - f*      test accuracy
       1   0.05 constant     40,000   1.97e-02    0.8850
       1   0.05 decaying     40,000   6.80e-04    0.8900
      10   0.50 constant      4,000   2.44e-02    0.8780
      10   0.50 decaying      4,000   1.31e-03    0.8890
     100   2.00 constant        400   8.93e-03    0.8830
   2,000   2.00 constant         20   1.82e-02    0.8875
   (optimal model's test accuracy 0.8915)

4. Five features divided by 100: loss gap after 2,000 steps, best of several step sizes
   condition number of X^T X / n: original 16, rescaled 145,389
   gradient descent: best step 3.0, gap 1.07e-01
   Adam:             best step 0.3, gap 3.08e-09

5. Minimum-variance weights, 5 assets, weights summing to 1
   equality only (Lagrange): x = [-0.0639  0.3848  0.4652  0.141   0.0729], multiplier 1.0103, stationarity residual 4.4e-16
   with x >= 0 (projected gradient): x = [0.     0.3252 0.4193 0.1352 0.1203]
   KKT check: gradient on the support [1.0211 1.0211 1.0211 1.0211] (all equal to the multiplier 1.0211), off the support [1.1895] (all >= it)
   SLSQP reference: max difference 1.0e-10

6. Underdetermined least squares, 20 equations, 100 unknowns; minimum-norm solution has norm 0.5217
   GD from zero            residual 2.8e-17, norm 0.5217, distance to the minimum-norm solution 1.2e-15
   GD from a random start  residual 1.2e-15, norm 9.2688, distance to the minimum-norm solution 9.3e+00
   separable data, unregularized logistic loss: angle between GD's w and the max-margin direction
   after      10 steps: |w| =    2.13, angle 2.072 degrees
   after     100 steps: |w| =    5.18, angle 1.025 degrees
   after   1,000 steps: |w| =    9.41, angle 1.067 degrees
   after  10,000 steps: |w| =   14.65, angle 0.756 degrees
   after 100,000 steps: |w| =   20.71, angle 0.520 degrees
```

**Reading it.** Section 1 matches theory exactly for gradient descent: 57,565 iterations measured and predicted at κ = 10,000. The accelerated methods take 1.3 to 2 times their predicted counts, because with tuned parameters their iteration has a repeated root at the extreme eigenvalues, which multiplies the geometric rate by a factor growing like k (the L4 layer checks this). Section 2 ranks the methods by cost per digit: Newton's 7 expensive steps win at d = 20, while L-BFGS, with 31 cheap steps, is the method that would still work at d = 10⁶. Section 3 shows the noise floor of constant-step SGD and its removal by decay. It also shows that a gap of 10⁻² in training loss barely moves test accuracy. Section 4 is the strongest argument for adaptive methods or, equally, for standardizing features. The angles in section 6 shrink slowly, roughly like 1/log t, which is exactly the rate the theory of the L6 layer predicts.

## [L4] Theory: rates, lower bounds and duality

This layer proves the rates the Python layer measured, states the lower bounds that make Nesterov's method optimal, and sets out the duality theory behind the KKT conditions. Throughout, f is *L-smooth* when its gradient is L-Lipschitz, *μ-strongly convex* when f(x) − (μ/2)‖x‖² is convex, and κ = L/μ.

### The descent lemma and the nonconvex rate

L-smoothness bounds f above by a quadratic:

```math
f(y) \le f(x) + \nabla f(x)^\top (y - x) + \tfrac{L}{2}\,\lVert y - x \rVert^2 .
```

Minimizing the right side over y gives the step y = x − ∇f(x)/L and a guaranteed decrease, f(y) ≤ f(x) − ‖∇f(x)‖²/(2L). Summing over k steps and using f ≥ f\*:

```math
\min_{t \lt k} \lVert \nabla f(x_t) \rVert^2 \;\le\; \frac{1}{k}\sum_{t \lt k} \lVert \nabla f(x_t) \rVert^2 \;\le\; \frac{2L\,\bigl(f(x_0) - f^\star\bigr)}{k}.
```

No convexity was used. This is the guarantee for nonconvex problems: gradient descent reaches an approximately stationary point, ‖∇f‖ ≤ ε, within 2L(f(x₀) − f\*)/ε² steps. It says nothing about which stationary point, or whether it is a minimum. From a random start, gradient descent almost surely avoids *strict* saddle points, those with a direction of negative curvature (Lee et al., 2016), and adding small random perturbations makes the escape fast (Jin et al., 2017).

### Linear convergence from the Polyak–Łojasiewicz condition

f satisfies the *Polyak–Łojasiewicz (PL) inequality* with constant μ if ½‖∇f(x)‖² ≥ μ(f(x) − f\*) everywhere: the gradient is large wherever the loss is far from optimal. Inserting it into the descent lemma gives

```math
f(x_{k+1}) - f^\star \le \Bigl(1 - \frac{\mu}{L}\Bigr)\bigl(f(x_k) - f^\star\bigr) \quad\Longrightarrow\quad f(x_k) - f^\star \le \Bigl(1 - \frac{1}{\kappa}\Bigr)^{k}\bigl(f(x_0) - f^\star\bigr).
```

Strong convexity implies PL, but PL needs neither convexity nor a unique minimizer. Least squares ½‖Xw − y‖² with more unknowns than equations is not strongly convex: the 20 × 100 problem of the Python layer has an 80-dimensional set of solutions. When X has full row rank it still satisfies PL, with μ equal to the square of the smallest singular value of X, which is why gradient descent drove its residual to 10⁻¹⁷ at a linear rate. Liu, Zhu and Belkin (2022) argue that wide neural networks satisfy a version of PL near their initialization, one explanation of why their training loss falls so reliably.

### Convex rates and the lower bounds

| Assumptions | Method | Guarantee after k steps | Steps for accuracy ε |
| --- | --- | --- | --- |
| L-smooth, nonconvex | GD, step 1/L | min ‖∇f‖² ≤ 2L(f(x₀) − f\*)/k | O(1/ε²) for ‖∇f‖ ≤ ε |
| L-smooth, convex | GD, step 1/L | f − f\* ≤ L‖x₀ − x\*‖²/(2k) | O(1/ε) |
| L-smooth, convex | Nesterov | f − f\* ≤ 2L‖x₀ − x\*‖²/(k + 1)² | O(1/√ε) |
| μ-strongly convex, or PL | GD, step 1/L | f − f\* ≤ (1 − 1/κ)ᵏ (f(x₀) − f\*) | O(κ log(1/ε)) |
| μ-strongly convex | Nesterov | f − f\* ≤ (1 − 1/√κ)ᵏ (f(x₀) − f\* + μ‖x₀ − x\*‖²/2) | O(√κ log(1/ε)) |
| Convex, unbiased gradients with bounded variance | SGD, step ∝ 1/√k, averaged iterate | E\[f\] − f\* = O(1/√k) | O(1/ε²) |
| μ-strongly convex, same noise | SGD, step ∝ 1/(μt), averaged iterate | E\[f\] − f\* = O(1/k) | O(1/ε) |
| L-smooth nonconvex, same noise | SGD, step ∝ 1/√k | min E‖∇f‖² = O(1/√k) | O(1/ε⁴) for ‖∇f‖ ≤ ε |

The convex rate for gradient descent comes from combining the descent lemma with convexity, f(x) − f\* ≤ ∇f(x)ᵀ(x − x\*), which makes ‖xₖ − x\*‖² telescope. The nonconvex stochastic rate is due to Ghadimi and Lan (2013).

The accelerated rates cannot be beaten. Nesterov (2004, section 2.1.2) considers any method whose iterate xₖ lies in x₀ + span{∇f(x₀), …, ∇f(xₖ₋₁)}. For it he constructs an L-smooth convex quadratic, in dimension 2k + 1, on which f(xₖ) − f\* ≥ 3L‖x₀ − x\*‖²/(32(k + 1)²), and a strongly convex one on which ‖xₖ − x\*‖ ≥ ((√κ − 1)/(√κ + 1))ᵏ‖x₀ − x\*‖. The worst function is a chain: its Hessian is tridiagonal, so each gradient reveals one more coordinate. Nesterov's method matches both bounds up to constants, so it is optimal among first-order methods, and gradient descent is not. The stochastic rates are optimal for their settings too. There the gradient noise, not the curvature, sets the barrier, which is why momentum helps little once SGD reaches its noise floor.

### What momentum does on a quadratic, and where it stops

On f(x) = ½xᵀAx each eigen-direction evolves on its own. Gradient descent multiplies the component along eigenvalue λ by 1 − ηλ, and the best single step, η = 2/(L + μ), makes the worst factor (κ − 1)/(κ + 1) ≈ 1 − 2/κ. Heavy ball turns each direction into a two-term recurrence, eₖ₊₁ = (1 + β − ηλ)eₖ − βeₖ₋₁, whose characteristic roots have modulus √β whenever they are complex. Polyak's choice, η = 4/(√L + √μ)² and β = ((√κ − 1)/(√κ + 1))², puts every eigenvalue in that regime, so every direction contracts by (√κ − 1)/(√κ + 1) ≈ 1 − 2/√κ. Replacing κ by √κ is the whole of acceleration.

At the two extreme eigenvalues the roots coincide, and a repeated root multiplies the geometric rate by a factor linear in k. The script below checks this at κ = 10,000. For heavy ball, |xₖ|/ρᵏ grows from 2.98 at k = 100 to 16.84 at k = 800. Nesterov's method, whose rate with step 1/L is 1 − 1/√κ, also has a repeated root at λ = μ, and its ratio grows from 2 to 9. That factor is why the Python layer measured 953 and 919 iterations where the pure geometric rate predicts 576.

Beyond quadratics, heavy ball loses its guarantee. Lessard, Recht and Packard (2016) built a one-dimensional function, 1-strongly convex and 25-smooth, made of three quadratic pieces, on which heavy ball with Polyak's parameters falls into a cycle of three points instead of converging. Goujaud, Taylor and Dieuleveut (2023) then proved that no choice of parameters makes heavy ball both accelerated on quadratics and convergent on every smooth strongly convex function. Nesterov's method keeps its accelerated guarantee on the whole class. That is the theoretical case for it; in deep learning, where neither guarantee applies, both are used.

```python
"""Chapter 1.9, L4: two facts about momentum, checked numerically.

(a) With tuned parameters on a quadratic, heavy ball and Nesterov have a repeated root at the
    extreme eigenvalues, so the error is (constant + constant * k) * rho^k rather than rho^k.
(b) Heavy ball tuned for quadratics can cycle on a smooth, strongly convex function that is not
    quadratic: the counterexample of Lessard, Recht and Packard (2016).
Run:  python3 ch1_9_momentum_theory.py
"""
import math

import numpy as np

# --- (a) repeated roots: |x_k| / rho^k grows linearly in k ---------------------------------
kappa = 10_000.0
A = np.array([1.0, kappa])
L, mu = kappa, 1.0
eta_hb = 4 / (math.sqrt(L) + math.sqrt(mu)) ** 2
beta_hb = ((math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)) ** 2
beta_nag = (math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)
rho_hb, rho_nag = math.sqrt(beta_hb), 1 - 1 / math.sqrt(kappa)
print(f"(a) kappa = {kappa:,.0f}: |x_k| / rho^k along the eigenvalue-1 direction "
      f"(rho = {rho_hb:.4f} for heavy ball, {rho_nag:.4f} for Nesterov)")
x_hb, p_hb = np.ones(2), np.ones(2)
x_n, p_n = np.ones(2), np.ones(2)
for k in range(1, 801):
    x_hb, p_hb = x_hb - eta_hb * A * x_hb + beta_hb * (x_hb - p_hb), x_hb
    y = x_n + beta_nag * (x_n - p_n)
    x_n, p_n = y - A * y / L, x_n
    if k in (100, 200, 400, 800):
        print(f"   k = {k:3d}: heavy ball {abs(x_hb[0]) / rho_hb**k:6.2f}, Nesterov {abs(x_n[0]) / rho_nag**k:5.2f}")
print(f"   (Nesterov with step 1/L sets the eigenvalue-{kappa:,.0f} direction to zero in one step: {x_n[1]:.1f})")


# --- (b) heavy ball cycling on a non-quadratic strongly convex function --------------------
def grad(x):
    """Gradient of a 1-strongly convex, 25-smooth function made of three quadratic pieces."""
    if x < 1:
        return 25 * x
    if x < 2:
        return x + 24
    return 25 * x - 24


mu, L = 1.0, 25.0
kappa = L / mu
eta = 4 / (math.sqrt(L) + math.sqrt(mu)) ** 2
beta = ((math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)) ** 2
beta_nag = (math.sqrt(kappa) - 1) / (math.sqrt(kappa) + 1)
print(f"\n(b) mu = {mu:.0f}, L = {L:.0f}: heavy ball step {eta:.4f}, momentum {beta:.4f}; "
      "start x = 3.3, minimum at x = 0")
x, prev = 3.3, 3.3
for k in range(1, 201):
    x, prev = x - eta * grad(x) + beta * (x - prev), x
    if k > 194:
        print(f"   heavy ball, step {k}: x = {x:+.4f}")
x = 3.3
for _ in range(200):
    x -= 2 / (L + mu) * grad(x)
print(f"   gradient descent after 200 steps: x = {x:.1e}")
x, prev = 3.3, 3.3
for _ in range(200):
    y = x + beta_nag * (x - prev)
    x, prev = y - grad(y) / L, x
print(f"   Nesterov after 200 steps: |x| = {abs(x):.1e}")
```

Output:

```text
(a) kappa = 10,000: |x_k| / rho^k along the eigenvalue-1 direction (rho = 0.9802 for heavy ball, 0.9900 for Nesterov)
   k = 100: heavy ball   2.98, Nesterov  2.00
   k = 200: heavy ball   4.96, Nesterov  3.00
   k = 400: heavy ball   8.92, Nesterov  5.00
   k = 800: heavy ball  16.84, Nesterov  9.00
   (Nesterov with step 1/L sets the eigenvalue-10,000 direction to zero in one step: 0.0)

(b) mu = 1, L = 25: heavy ball step 0.1111, momentum 0.4444; start x = 3.3, minimum at x = 0
   heavy ball, step 195: x = +0.6465
   heavy ball, step 196: x = -1.8024
   heavy ball, step 197: x = +2.1159
   heavy ball, step 198: x = +0.6465
   heavy ball, step 199: x = -1.8024
   heavy ball, step 200: x = +2.1159
   gradient descent after 200 steps: x = 1.2e-07
   Nesterov after 200 steps: |x| = 0.0e+00
```

The ratios grow in equal steps (about 2 per 100 iterations for heavy ball, exactly 1 per 100 for Nesterov), the signature of a factor linear in k. In part (b) heavy ball repeats the same three points after 200 steps. Gradient descent converges, slowly, and Nesterov's method lands exactly on 0: once its look-ahead point enters the inner piece, where f = 25x²/2, a step of 1/L = 1/25 is an exact Newton step.

### Duality

For the problem "minimize f(x) subject to gᵢ(x) ≤ 0 and Ax = b", the *Lagrange dual function* is

```math
d(\lambda, \nu) = \inf_x \Bigl[\, f(x) + \sum_i \lambda_i\, g_i(x) + \nu^\top (Ax - b) \Bigr], \qquad \lambda \ge 0 .
```

d is concave whatever f and g are, because it is an infimum of functions affine in (λ, ν). For any feasible x and any λ ≥ 0, d(λ, ν) ≤ f(x). This is *weak duality*: the dual optimum d\* bounds the primal optimum p\* from below, and p\* − d\* is the *duality gap*. For convex problems that satisfy *Slater's condition*, a point with every gᵢ(x) < 0 strictly and Ax = b, the gap is zero. This is *strong duality*, and then the KKT conditions of the L3 layer are exactly the conditions for a primal–dual pair to be optimal. Duality also gives a stopping rule: a feasible x and a dual-feasible (λ, ν) bracket the optimum, so f(x) − d(λ, ν) certifies how far from optimal x can be.

The support vector machine is the classic payoff. Its soft-margin primal is: minimize ½‖w‖² + C Σ ξᵢ subject to yᵢ(wᵀxᵢ + b) ≥ 1 − ξᵢ and ξᵢ ≥ 0. Its dual is

```math
\max_{\alpha}\; \sum_i \alpha_i - \tfrac12 \sum_{i,j} \alpha_i \alpha_j\, y_i y_j\, x_i^\top x_j \quad \text{subject to } 0 \le \alpha_i \le C,\ \ \sum_i \alpha_i y_i = 0 .
```

Three facts follow from it. The data enter only through inner products xᵢᵀxⱼ, so replacing them with a kernel k(xᵢ, xⱼ) fits a linear classifier in a feature space that is never built: the *kernel trick*. Complementary slackness forces αᵢ = 0 for every point strictly outside the margin, so the solution w = Σ αᵢyᵢxᵢ depends only on the *support vectors*. And the dual is a quadratic program with box constraints and one equality, which coordinate methods such as SMO (Platt, 1998) solve efficiently. The hard-margin case, C = ∞, is the max-margin problem that SLSQP solved in section 6 of the Python layer.

## [L4] Rust: an optimizer library

The crate `optim` defines two traits. An `Objective` returns a value and a gradient; an `Optimizer` turns a gradient into an update. On top of them it builds SGD with heavy-ball or Nesterov momentum (in the parametrization PyTorch uses), Adam and AdamW, an Armijo backtracking line search, and L-BFGS with the two-loop recursion. Test problems are a diagonal quadratic, the extended Rosenbrock function and L2-regularized logistic regression on synthetic data drawn with the `prob` crate of chapter [1.7](07-probability.md).

```toml
[package]
name = "optim"
version = "0.1.0"
edition = "2024"

[dependencies]
prob = { path = "../prob" }
```

`src/lib.rs`, without its tests:

```rust
//! Chapter 1.9: optimizers (SGD with momentum, Nesterov, Adam, AdamW),
//! a backtracking line search, and L-BFGS.

use std::collections::VecDeque;

/// A differentiable function to minimize.
pub trait Objective {
    fn dim(&self) -> usize;
    /// Returns f(x) and writes the gradient into `grad`.
    fn value_grad(&self, x: &[f64], grad: &mut [f64]) -> f64;
}

/// An update rule: given the gradient at x, move x in place.
pub trait Optimizer {
    fn step(&mut self, x: &mut [f64], grad: &[f64]);
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

pub fn norm(a: &[f64]) -> f64 {
    dot(a, a).sqrt()
}

/// SGD with optional momentum, in the form PyTorch uses:
/// v <- momentum * v + g, then x <- x - lr * v (heavy ball)
/// or x <- x - lr * (g + momentum * v) (Nesterov).
pub struct Sgd {
    pub lr: f64,
    pub momentum: f64,
    pub nesterov: bool,
    velocity: Vec<f64>,
}

impl Sgd {
    pub fn new(dim: usize, lr: f64, momentum: f64, nesterov: bool) -> Self {
        Sgd {
            lr,
            momentum,
            nesterov,
            velocity: vec![0.0; dim],
        }
    }
}

impl Optimizer for Sgd {
    fn step(&mut self, x: &mut [f64], grad: &[f64]) {
        for ((xi, vi), &gi) in x.iter_mut().zip(self.velocity.iter_mut()).zip(grad) {
            *vi = self.momentum * *vi + gi;
            let direction = if self.nesterov {
                gi + self.momentum * *vi
            } else {
                *vi
            };
            *xi -= self.lr * direction;
        }
    }
}

/// Adam (Kingma and Ba, 2015) with bias correction. A nonzero `weight_decay`
/// gives AdamW: the decay is applied to x directly, not added to the gradient.
pub struct Adam {
    pub lr: f64,
    pub beta1: f64,
    pub beta2: f64,
    pub eps: f64,
    pub weight_decay: f64,
    m: Vec<f64>,
    v: Vec<f64>,
    t: i32,
}

impl Adam {
    pub fn new(dim: usize, lr: f64) -> Self {
        Adam {
            lr,
            beta1: 0.9,
            beta2: 0.999,
            eps: 1e-8,
            weight_decay: 0.0,
            m: vec![0.0; dim],
            v: vec![0.0; dim],
            t: 0,
        }
    }

    pub fn with_weight_decay(mut self, weight_decay: f64) -> Self {
        self.weight_decay = weight_decay;
        self
    }
}

impl Optimizer for Adam {
    fn step(&mut self, x: &mut [f64], grad: &[f64]) {
        self.t += 1;
        let bc1 = 1.0 - self.beta1.powi(self.t);
        let bc2 = 1.0 - self.beta2.powi(self.t);
        for (((xi, mi), vi), &gi) in x
            .iter_mut()
            .zip(self.m.iter_mut())
            .zip(self.v.iter_mut())
            .zip(grad)
        {
            *xi -= self.lr * self.weight_decay * *xi;
            *mi = self.beta1 * *mi + (1.0 - self.beta1) * gi;
            *vi = self.beta2 * *vi + (1.0 - self.beta2) * gi * gi;
            *xi -= self.lr * (*mi / bc1) / ((*vi / bc2).sqrt() + self.eps);
        }
    }
}

/// Where an optimizer run ended.
#[derive(Debug, Clone)]
pub struct Outcome {
    pub x: Vec<f64>,
    pub value: f64,
    pub iterations: usize,
    pub evaluations: usize,
}

/// Runs `opt` from `x0` until f(x) <= target or `max_iter` updates.
pub fn run<O: Objective, P: Optimizer>(
    obj: &O,
    opt: &mut P,
    x0: &[f64],
    target: f64,
    max_iter: usize,
) -> Outcome {
    let mut x = x0.to_vec();
    let mut g = vec![0.0; obj.dim()];
    for k in 0..max_iter {
        let f = obj.value_grad(&x, &mut g);
        if f <= target {
            return Outcome {
                x,
                value: f,
                iterations: k,
                evaluations: k + 1,
            };
        }
        opt.step(&mut x, &g);
    }
    let value = obj.value_grad(&x, &mut g);
    Outcome {
        x,
        value,
        iterations: max_iter,
        evaluations: max_iter + 1,
    }
}

/// Armijo backtracking: tries t = t0, t0/2, t0/4, ... until
/// f(x + t d) <= f(x) + c t g^T d. Writes the accepted point and its gradient
/// into `x_new` and `g_new`; returns (t, f(x + t d), evaluations), or None if
/// d is not a descent direction or no step is accepted.
#[allow(clippy::too_many_arguments)]
pub fn backtracking<O: Objective>(
    obj: &O,
    x: &[f64],
    f: f64,
    g: &[f64],
    d: &[f64],
    t0: f64,
    x_new: &mut [f64],
    g_new: &mut [f64],
) -> Option<(f64, f64, usize)> {
    const C: f64 = 1e-4;
    let slope = dot(g, d);
    if slope >= 0.0 {
        return None;
    }
    let mut t = t0;
    for evals in 1..=60 {
        for ((xn, &xi), &di) in x_new.iter_mut().zip(x).zip(d) {
            *xn = xi + t * di;
        }
        let f_new = obj.value_grad(x_new, g_new);
        if f_new <= f + C * t * slope {
            return Some((t, f_new, evals));
        }
        t *= 0.5;
    }
    None
}

/// L-BFGS with `memory` correction pairs and the Armijo line search above.
/// Stops when the gradient norm falls below `grad_tol`, or when a step lowers f
/// by less than 1e-15 relative to |f| (the limit of double precision).
pub fn lbfgs<O: Objective>(
    obj: &O,
    x0: &[f64],
    memory: usize,
    grad_tol: f64,
    max_iter: usize,
) -> Outcome {
    let n = obj.dim();
    let mut x = x0.to_vec();
    let mut g = vec![0.0; n];
    let mut f = obj.value_grad(&x, &mut g);
    let mut evaluations = 1;
    let (mut x_new, mut g_new) = (vec![0.0; n], vec![0.0; n]);
    let mut pairs: VecDeque<(Vec<f64>, Vec<f64>, f64)> = VecDeque::with_capacity(memory); // (s, y, 1 / y^T s)
    for k in 0..max_iter {
        if norm(&g) <= grad_tol {
            return Outcome {
                x,
                value: f,
                iterations: k,
                evaluations,
            };
        }
        // two-loop recursion: q <- H g, with H the implied inverse-Hessian approximation
        let mut q = g.clone();
        let mut alpha = vec![0.0; pairs.len()];
        for (i, (s, y, rho)) in pairs.iter().enumerate().rev() {
            alpha[i] = rho * dot(s, &q);
            q.iter_mut()
                .zip(y)
                .for_each(|(qj, yj)| *qj -= alpha[i] * yj);
        }
        let gamma = match pairs.back() {
            Some((s, y, _)) => dot(s, y) / dot(y, y),
            None => 1.0 / norm(&g), // first step: unit length along -g
        };
        q.iter_mut().for_each(|qj| *qj *= gamma);
        for (i, (s, y, rho)) in pairs.iter().enumerate() {
            let beta = rho * dot(y, &q);
            q.iter_mut()
                .zip(s)
                .for_each(|(qj, sj)| *qj += (alpha[i] - beta) * sj);
        }
        let d: Vec<f64> = q.iter().map(|v| -v).collect();
        let Some((_, f_next, evals)) =
            backtracking(obj, &x, f, &g, &d, 1.0, &mut x_new, &mut g_new)
        else {
            break;
        };
        evaluations += evals;
        let s: Vec<f64> = x_new.iter().zip(&x).map(|(a, b)| a - b).collect();
        let y: Vec<f64> = g_new.iter().zip(&g).map(|(a, b)| a - b).collect();
        let sy = dot(&s, &y);
        if sy > 1e-10 * norm(&s) * norm(&y) {
            // keep only pairs with positive curvature, so H stays positive definite
            if pairs.len() == memory {
                pairs.pop_front();
            }
            pairs.push_back((s, y, 1.0 / sy));
        }
        std::mem::swap(&mut x, &mut x_new);
        std::mem::swap(&mut g, &mut g_new);
        let stalled = f - f_next <= 1e-15 * f.abs().max(1.0);
        f = f_next;
        if stalled {
            return Outcome {
                x,
                value: f,
                iterations: k + 1,
                evaluations,
            };
        }
    }
    Outcome {
        x,
        value: f,
        iterations: max_iter,
        evaluations,
    }
}

/// f(x) = 1/2 sum_i a_i x_i^2.
pub struct Quadratic {
    pub diag: Vec<f64>,
}

impl Objective for Quadratic {
    fn dim(&self) -> usize {
        self.diag.len()
    }
    fn value_grad(&self, x: &[f64], grad: &mut [f64]) -> f64 {
        for ((gi, &ai), &xi) in grad.iter_mut().zip(&self.diag).zip(x) {
            *gi = ai * xi;
        }
        0.5 * self.diag.iter().zip(x).map(|(a, v)| a * v * v).sum::<f64>()
    }
}

/// Extended Rosenbrock (Moré, Garbow and Hillstrom, 1981): n/2 independent copies of
/// 100 (x_{2i+1} - x_{2i}^2)^2 + (1 - x_{2i})^2. n must be even; minimum 0 at all ones.
pub struct Rosenbrock {
    pub n: usize,
}

impl Objective for Rosenbrock {
    fn dim(&self) -> usize {
        self.n
    }
    fn value_grad(&self, x: &[f64], grad: &mut [f64]) -> f64 {
        let mut f = 0.0;
        // as_chunks views the slices as [f64; 2] pairs, so each pair destructures by name.
        let (pairs, grads) = (x.as_chunks::<2>().0, grad.as_chunks_mut::<2>().0);
        for (&[x0, x1], g) in pairs.iter().zip(grads) {
            let (a, b) = (x1 - x0 * x0, 1.0 - x0);
            f += 100.0 * a * a + b * b;
            *g = [-400.0 * x0 * a - 2.0 * b, 200.0 * a];
        }
        f
    }
}

/// Mean logistic loss with L2 penalty lam/2 |w|^2; `features` is row-major n x d.
pub struct Logistic {
    pub features: Vec<f64>,
    pub labels: Vec<f64>,
    pub d: usize,
    pub lam: f64,
}

impl Logistic {
    /// n points in d dimensions with standard normal features and labels drawn from a logistic model.
    pub fn synthetic(n: usize, d: usize, lam: f64, rng: &mut prob::Rng) -> Self {
        let w_true: Vec<f64> = (0..d).map(|_| rng.normal()).collect();
        let features: Vec<f64> = (0..n * d).map(|_| rng.normal()).collect();
        let labels = features
            .chunks(d)
            .map(|row| {
                let p = 1.0 / (1.0 + (-dot(row, &w_true)).exp());
                if rng.uniform() < p { 1.0 } else { 0.0 }
            })
            .collect();
        Logistic {
            features,
            labels,
            d,
            lam,
        }
    }
}

impl Objective for Logistic {
    fn dim(&self) -> usize {
        self.d
    }
    fn value_grad(&self, w: &[f64], grad: &mut [f64]) -> f64 {
        let n = self.labels.len() as f64;
        grad.iter_mut()
            .zip(w)
            .for_each(|(g, wi)| *g = self.lam * wi);
        let mut loss = 0.0;
        for (row, &y) in self.features.chunks(self.d).zip(&self.labels) {
            let z = dot(row, w);
            loss += z.max(0.0) + (-z.abs()).exp().ln_1p() - y * z; // log(1 + e^z) - y z, computed stably
            let r = (1.0 / (1.0 + (-z).exp()) - y) / n;
            grad.iter_mut().zip(row).for_each(|(g, xi)| *g += r * xi);
        }
        loss / n + 0.5 * self.lam * dot(w, w)
    }
}
```

The five tests in the same file check that:

- the gradients of the logistic and Rosenbrock objectives agree with central finite differences;
- on the quadratic with κ = 100, gradient descent and tuned heavy-ball momentum stop after exactly 576 and 83 iterations, the counts the Python layer measured, which confirms that PyTorch's momentum form is Polyak's heavy ball;
- Adam's first step moves every coordinate by lr whatever the size of its gradient, and AdamW with zero gradient shrinks x by the factor 1 − lr · weight decay per step;
- the line search accepts only steps with sufficient decrease and refuses an ascent direction;
- L-BFGS reaches (1, 1) on Rosenbrock to 10⁻⁸ and solves a logistic regression to gradient norm 10⁻⁸ in under 100 iterations, stopping cleanly when asked for an unreachable tolerance.

`cargo test --release` passes all five, and `cargo clippy --all-targets` reports nothing.

`src/main.rs` races the methods on Rosenbrock's function, giving each the best setting from a small grid, then runs L-BFGS on the extended Rosenbrock function at three sizes:

```rust
use std::time::Instant;

use optim::{Adam, Optimizer, Outcome, Rosenbrock, Sgd, lbfgs, run};

/// A labelled way to build a fresh optimizer.
type Setting<P> = (String, Box<dyn Fn() -> P>);

/// Best (fewest updates) of several runs, with the setting that produced it and the wall time of that run.
fn best<P: Optimizer>(
    settings: &[Setting<P>],
    obj: &Rosenbrock,
    x0: &[f64],
) -> (String, Outcome, f64) {
    let mut winner: Option<(String, Outcome, f64)> = None;
    for (label, make) in settings {
        let mut opt = make();
        let t0 = Instant::now();
        let out = run(obj, &mut opt, x0, 1e-10, 200_000);
        let secs = t0.elapsed().as_secs_f64();
        if out.value <= 1e-10
            && winner
                .as_ref()
                .is_none_or(|w| out.iterations < w.1.iterations)
        {
            winner = Some((label.clone(), out, secs));
        }
    }
    winner.expect("no setting converged")
}

fn momentum_grid(nesterov: bool) -> Vec<Setting<Sgd>> {
    let mut grid: Vec<Setting<Sgd>> = Vec::new();
    for lr in [5e-5, 1e-4, 2e-4, 5e-4] {
        for m in [0.9, 0.99] {
            grid.push((
                format!("lr {lr:.0e}, momentum {m}"),
                Box::new(move || Sgd::new(2, lr, m, nesterov)),
            ));
        }
    }
    grid
}

fn main() {
    let r = Rosenbrock { n: 2 };
    let x0 = [-1.2, 1.0];
    println!("1. Rosenbrock from (-1.2, 1): updates until f < 1e-10, best setting of a small grid");
    println!("   method              best setting                   updates   gradients   time");
    let gd: Vec<Setting<Sgd>> = [2e-4, 5e-4, 1e-3, 1.5e-3]
        .into_iter()
        .map(|lr| {
            (
                format!("lr {lr:.1e}"),
                Box::new(move || Sgd::new(2, lr, 0.0, false)) as Box<dyn Fn() -> Sgd>,
            )
        })
        .collect();
    let adam: Vec<Setting<Adam>> = [1e-3, 1e-2, 0.1, 0.3, 1.0]
        .into_iter()
        .map(|lr| {
            (
                format!("lr {lr}"),
                Box::new(move || Adam::new(2, lr)) as Box<dyn Fn() -> Adam>,
            )
        })
        .collect();
    let rows = [
        ("gradient descent", best(&gd, &r, &x0)),
        ("heavy-ball momentum", best(&momentum_grid(false), &r, &x0)),
        ("Nesterov momentum", best(&momentum_grid(true), &r, &x0)),
        ("Adam", best(&adam, &r, &x0)),
    ];
    for (name, (label, out, secs)) in &rows {
        println!(
            "   {name:<19} {label:<30} {:7}   {:9}   {:6.2} ms",
            out.iterations,
            out.evaluations,
            secs * 1e3
        );
    }
    let t0 = Instant::now();
    let out = lbfgs(&r, &x0, 10, 1e-10, 10_000);
    let secs = t0.elapsed().as_secs_f64();
    println!(
        "   {:<19} {:<30} {:7}   {:9}   {:6.2} ms",
        "L-BFGS",
        "memory 10, Armijo line search",
        out.iterations,
        out.evaluations,
        secs * 1e3
    );
    println!(
        "   (L-BFGS ends at f = {:.1e}, x = ({:.10}, {:.10}))",
        out.value, out.x[0], out.x[1]
    );

    println!("\n2. L-BFGS (memory 10) on the extended Rosenbrock function as the dimension grows");
    println!(
        "   (n/2 independent 2-D copies, each started near (-1.2, 1) with random jitter; stop at |grad f| < 1e-6)"
    );
    println!(
        "   dimension    iterations   gradients   final f     time         memory for the pairs"
    );
    let mut rng = prob::Rng::seed(19);
    for n in [100, 10_000, 100_000] {
        let obj = Rosenbrock { n };
        let start: Vec<f64> = (0..n)
            .map(|i| if i % 2 == 0 { -1.2 } else { 1.0 } + 0.1 * rng.normal())
            .collect();
        let t0 = Instant::now();
        let out = lbfgs(&obj, &start, 10, 1e-6, 10_000);
        let secs = t0.elapsed().as_secs_f64();
        let mib = (2 * 10 * n * 8) as f64 / (1024.0 * 1024.0);
        println!(
            "   {n:>9}    {:10}   {:9}   {:.1e}   {:9.1} ms   {mib:8.2} MiB",
            out.iterations,
            out.evaluations,
            out.value,
            secs * 1e3
        );
    }
}
```

Output of `cargo run --release`:

```text
1. Rosenbrock from (-1.2, 1): updates until f < 1e-10, best setting of a small grid
   method              best setting                   updates   gradients   time
   gradient descent    lr 1.5e-3                        17719       17720     0.23 ms
   heavy-ball momentum lr 2e-4, momentum 0.99            2142        2143     0.03 ms
   Nesterov momentum   lr 2e-4, momentum 0.99            1543        1544     0.03 ms
   Adam                lr 0.3                             941         942     0.06 ms
   L-BFGS              memory 10, Armijo line search       46          56     0.01 ms
   (L-BFGS ends at f = 5.1e-22, x = (1.0000000000, 1.0000000000))

2. L-BFGS (memory 10) on the extended Rosenbrock function as the dimension grows
   (n/2 independent 2-D copies, each started near (-1.2, 1) with random jitter; stop at |grad f| < 1e-6)
   dimension    iterations   gradients   final f     time         memory for the pairs
         100           177         204   6.6e-14         0.3 ms       0.02 MiB
       10000           521         583   1.8e-15       111.0 ms       1.53 MiB
      100000           698         771   2.0e-14      1793.7 ms      15.26 MiB
```

The counts are identical in every run. Across four runs the times ranged from 0.21 to 0.28 ms for gradient descent, 0.01 to 0.02 ms for L-BFGS in two dimensions, 108 to 113 ms at n = 10,000 and 1.8 to 2.1 s at n = 100,000.

**Reading it.** Rosenbrock's valley has curvature about 1,002 across it and 0.4 along it at the minimum, a condition number near 2,500. That caps gradient descent's step below 2/1,002 ≈ 0.002, so it needs 17,719 updates. Momentum cuts this by a factor of 8 to 11, and Adam, which rescales each coordinate, by 19. L-BFGS needs 56 gradient evaluations, about 28 times fewer than the best momentum run, and ends at f = 5 × 10⁻²² because its curvature pairs learn the valley's shape. Section 2 shows the costs that keep L-BFGS out of deep learning. Each iteration touches 2m vectors of length n, so the pairs alone take 15 MiB at n = 100,000. Per-iteration time grows faster than n (about 0.2 ms at n = 10,000, 2.6 to 3.0 ms at n = 100,000) once those pairs outgrow the 2 MiB per-core L2 cache of this machine. The iteration count also grows with n, from 177 to 698, although the copies are independent: one step size and one set of curvature pairs must serve all of them at once.

## [L5] Architecture: optimizers in production systems

At scale the choice of optimizer is also a choice of memory, communication and failure modes. This layer covers what large training runs do about each.

### The optimizer is part of the model's footprint

Every parameter carries optimizer state: none for plain SGD, one vector for momentum, two (m and v) for Adam. Mixed-precision training keeps 16-bit weights and gradients for the arithmetic and a 32-bit master copy for the update, so mixed-precision Adam costs 2 + 2 + 12 = 16 bytes per parameter, the same as Adam in 32-bit arithmetic. Rajbhandari et al. (2020) use a 7.5-billion-parameter model trained on 64 GPUs as their worked example, and the script below reproduces their figures.

![ZeRO stage 3 cuts Adam's 120 GB per GPU to 1.88 GB. ch1_9_tuning.py output (ch1_9_memory.csv) · 7.5B parameters, 64 GPUs, model states only](images/09-2-zero-stage-3-cuts-adam-s.png)

*ch1\_9\_tuning.py output (ch1\_9\_memory.csv) · 7.5B parameters, 64 GPUs, model states only*

Three remedies attack those bytes. *Smaller state*: 8-bit optimizers quantize m and v blockwise (Dettmers et al., 2022), and Adafactor stores only row and column averages of v for each weight matrix (Shazeer and Stern, 2018). *Partitioning*: ZeRO gives each of N data-parallel workers 1/N of the optimizer state (stage 1), then also of the gradients (stage 2), then also of the parameters (stage 3). The first two stages keep the communication volume of plain data parallelism, and stage 3 adds about 50%. PyTorch's Fully Sharded Data Parallel (FSDP) implements the stage-3 design. *Offloading* moves state to CPU memory or disk at the cost of bandwidth. None of this counts activations, which chapter [1.6](06-automatic-differentiation.md)'s checkpointing trades for recomputation.

### Schedules and warmup

A constant step size stalls at the noise floor, as the Python layer showed: decaying the step cut SGD's final gap 29-fold at batch size 1. Production runs use a short linear *warmup* followed by a decay, often a cosine (Loshchilov and Hutter, 2017) or a linear ramp to zero. Warmup protects the first steps, when Adam's estimate of v rests on a handful of gradients and the weights are far from any region where the curvature is known. The *learning-rate range test* (Smith, 2017) finds a starting value cheaply: raise the step size exponentially over a few hundred steps and pick a value somewhat below the point where the loss stops falling.

### Batch size

At a fixed number of examples, a larger batch means fewer updates, each less noisy. In the Python layer, batch 100 with 400 updates beat full batch with 20. McCandlish et al. (2018) made the trade-off quantitative with the *gradient noise scale*. Below a critical batch size, doubling the batch nearly halves the number of steps needed; above it, extra examples per step buy little. Goyal et al. (2017) trained ResNet-50 on ImageNet with batches of 8,192 in one hour using two rules: scale the step size linearly with the batch, and warm up over the first five epochs. Layer-wise trust ratios, which scale each layer's step by ‖w‖/‖update‖, push further: LARS for convolutional networks (You, Gitman and Ginsburg, 2017) and LAMB, which trained BERT in 76 minutes (You et al., 2020).

### Stability

- *Gradient clipping* rescales the gradient whenever its global norm exceeds a threshold c, so g becomes c · g/‖g‖. It turns rare exploding gradients into bounded steps (Pascanu, Mikolov and Bengio, 2013) and is routine in training recurrent networks and transformers.
- *Loss scaling* multiplies the loss by a large factor S before backpropagation in fp16, so small gradients do not underflow, and divides by S before the update. The dynamic version halves S and skips the step whenever an overflow appears (Micikevicius et al., 2018). bfloat16 has the exponent range of fp32 and needs no loss scaling.
- *Decoupled weight decay.* L2 regularization added to Adam's gradient is divided by √v like everything else, so weights with large gradients are regularized least. AdamW applies the decay to the weights directly (Loshchilov and Hutter, 2019); the Rust layer's test checks its factor 1 − lr · decay per step.
- *Loss spikes* in long runs are usually handled operationally: lower the step size, skip the offending batches, or restart from a recent checkpoint.

### Hyperparameter search

The learning rate is the hyperparameter to tune first; Bengio (2012) calls it often the single most important one. For the rest, random search beats grid search at the same budget, because a grid spends its trials repeating the same few values of the hyperparameters that matter (Bergstra and Bengio, 2012). The script below checks that. *Bayesian optimization* fits a probabilistic model of the loss as a function of the hyperparameters and picks each next trial where the model expects improvement (Snoek, Larochelle and Adams, 2012). *Hyperband* and its asynchronous version ASHA stop unpromising trials early and spend the budget on the survivors (Li et al., 2018; Li et al., 2020). At the largest scales trials are unaffordable, which motivates *μP* (Yang et al., 2021): a parametrization of initialization and per-layer step sizes under which the best hyperparameters of a narrow model stay close to the best for a wide one, so they can be tuned small and transferred.

```python
"""Chapter 1.9, L5: optimizer memory at scale, and grid search versus random search.

Run:  python3 ch1_9_tuning.py
Writes ch1_9_memory.csv for the chapter's chart.
"""
import numpy as np

# --- 1. Bytes per parameter of model state, and what ZeRO partitioning leaves per GPU ------
params, gpus = 7.5e9, 64            # the worked example of Rajbhandari et al. (2020)
configs = [
    # name, weights, gradients, optimizer state (bytes per parameter)
    ("fp32 SGD", 4, 4, 0),
    ("fp32 SGD + momentum", 4, 4, 4),
    ("fp32 Adam", 4, 4, 8),
    ("mixed-precision Adam", 2, 2, 12),        # fp32 master weights + m + v
    ("mixed precision + 8-bit Adam states", 2, 2, 6),  # fp32 master weights + 1-byte m and v
]
print(f"1. Model-state memory per GPU for a {params / 1e9:.1f}B-parameter model (GB = 1e9 bytes)")
print("   configuration                         bytes/param   per GPU, plain data parallel")
rows = []
for name, w, g, s in configs:
    per = w + g + s
    print(f"   {name:<37} {per:11d}   {per * params / 1e9:8.1f} GB")
    rows.append((name, per * params / 1e9))
w, g, s = 2, 2, 12
zero = [("ZeRO stage 1: optimizer state split", w + g + s / gpus),
        ("ZeRO stage 2: + gradients split", w + (g + s) / gpus),
        ("ZeRO stage 3: + parameters split", (w + g + s) / gpus)]
print(f"   mixed-precision Adam partitioned over {gpus} GPUs:")
for name, per in zero:
    print(f"   {name:<37} {per:11.4f}   {per * params / 1e9:8.2f} GB")
    rows.append((name, per * params / 1e9))
with open("ch1_9_memory.csv", "w") as fh:
    fh.write("configuration,gb_per_gpu\n")
    for name, gb in rows:
        fh.write(f"{name},{gb:.2f}\n")

# --- 2. Grid search versus random search -----------------------------------------------------
# Loss depends strongly on one hyperparameter (a) and weakly on the others, as in
# Bergstra and Bengio (2012). Each repetition draws a new optimum uniformly in the unit cube.
rng = np.random.default_rng(12)
reps = 20_000
side = np.array([1, 3, 5]) / 6
print(f"\n2. Grid search versus random search with the same number of trials, mean over {reps:,} random optima")
print("   loss = (a - a*)^2 + 0.01 * (sum of squared errors in the other hyperparameters)")
print("   hyperparameters   trials   grid: values of a, mean best loss   random: values of a, mean best loss   random better")
for dims in [2, 4]:
    trials = 3**dims
    grid = np.array(np.meshgrid(*[side] * dims, indexing="ij")).reshape(dims, -1).T
    weights = np.array([1.0] + [0.01] * (dims - 1))
    opt = rng.random((reps, 1, dims))
    grid_best = (((grid[None] - opt) ** 2) @ weights).min(axis=1)
    random_best = (((rng.random((reps, trials, dims)) - opt) ** 2) @ weights).min(axis=1)
    print(f"   {dims:15d}   {trials:6d}   {3:5d}, {grid_best.mean():.5f}{'':>22}{trials:5d}, {random_best.mean():.5f}"
          f"{'':>18}{np.mean(random_best < grid_best):6.1%}")
```

Output:

```text
1. Model-state memory per GPU for a 7.5B-parameter model (GB = 1e9 bytes)
   configuration                         bytes/param   per GPU, plain data parallel
   fp32 SGD                                        8       60.0 GB
   fp32 SGD + momentum                            12       90.0 GB
   fp32 Adam                                      16      120.0 GB
   mixed-precision Adam                           16      120.0 GB
   mixed precision + 8-bit Adam states            10       75.0 GB
   mixed-precision Adam partitioned over 64 GPUs:
   ZeRO stage 1: optimizer state split        4.1875      31.41 GB
   ZeRO stage 2: + gradients split            2.2188      16.64 GB
   ZeRO stage 3: + parameters split           0.2500       1.88 GB

2. Grid search versus random search with the same number of trials, mean over 20,000 random optima
   loss = (a - a*)^2 + 0.01 * (sum of squared errors in the other hyperparameters)
   hyperparameters   trials   grid: values of a, mean best loss   random: values of a, mean best loss   random better
                 2        9       3, 0.00933                          9, 0.00742                   60.9%
                 4       81       3, 0.00948                         81, 0.00196                   77.3%
```

The memory figures match the paper's 120, 31.4, 16.6 and 1.9 GB. In the search experiment the 3 × 3 grid tries only three values of the important hyperparameter, while nine random trials try nine. With four hyperparameters the gap widens: the 81-point grid still tries three values of a, random search tries 81, and its mean best loss is almost five times lower.

## [L6] Research frontier: what the theory does not yet explain

The L4 theory assumes a fixed landscape, a step size below 2/L and a unique answer. Deep learning breaks all three: there are many global minima, practitioners use step sizes the descent lemma forbids, and the optimizer's choices affect how the model generalizes, not only how fast it trains.

### Implicit bias: which minimum gradient descent picks

When a model has more parameters than constraints, the optimizer, not the loss, decides which of the many minimizers it returns. For least squares the answer is exact. Every gradient Xᵀ(Xw − y) lies in the row space of X, so gradient descent never changes the component of w orthogonal to it. Started from zero, it converges to the minimum-norm solution X⁺y. In the Python layer it landed within 1.2 × 10⁻¹⁵ of it; started at random, it kept its random null-space component and finished with norm 9.27 instead of 0.52.

For classification on separable data the logistic loss has no minimizer at all: it decreases forever as ‖w‖ grows. Soudry et al. (2018) proved that the *direction* of w still converges, to the hard-margin SVM solution, but only at rate 1/log t. The Python layer measured exactly that slow approach: the angle to the max-margin direction fell from 2.07° after 10 steps to 0.52° after 100,000, not monotonically, while ‖w‖ grew by about 3 to 6 per tenfold increase in steps, like log t. The result generalizes: steepest descent with respect to a norm converges to the maximum-margin solution in that norm (Gunasekar et al., 2018), so sign-based methods, which are steepest descent in the ℓ∞ norm, prefer a different solution from gradient descent on the same data. Changing the optimizer can change the model, not just the training time.

### The edge of stability

The descent lemma guarantees progress only for step sizes below 2/L, where L is the largest curvature. Cohen et al. (2021) observed that full-batch gradient descent on neural networks does something the classical theory does not predict. The *sharpness*, the largest eigenvalue of the Hessian, rises during training (progressive sharpening) until it reaches 2/η. Then it stops rising and hovers at 2/η, while the loss keeps falling over the long run, though not at every step. The script below reproduces this on a small network.

```python
"""Chapter 1.9, L6: full-batch gradient descent on a small network runs at the edge of stability.

A 3-hidden-layer tanh network fits a smooth target by full-batch gradient descent on mean squared
error. Every 50 steps the script measures the sharpness, the largest eigenvalue of the Hessian, by
power iteration on Hessian-vector products (central differences of the analytic gradient).
Run:  python3 ch1_9_edge_of_stability.py      (about 20 seconds)
Writes ch1_9_sharpness.csv for the chapter's chart.
"""
import numpy as np

rng = np.random.default_rng(1)
n, d = 500, 10
widths = [d, 64, 64, 64, 1]
X = rng.normal(size=(n, d))
y = np.sin(X @ rng.normal(size=d)) + 0.5 * np.cos(2 * X @ rng.normal(size=d))
shapes = [(widths[i], widths[i + 1]) for i in range(len(widths) - 1)]
sizes = [a * b for a, b in shapes]


def unpack(p):
    out, o = [], 0
    for (a, b), s in zip(shapes, sizes):
        out.append(p[o:o + s].reshape(a, b))
        o += s
    return out


def loss_grad(p):
    Ws = unpack(p)
    acts, h = [X], X
    for W in Ws[:-1]:
        h = np.tanh(h @ W)
        acts.append(h)
    r = (h @ Ws[-1]).ravel() - y
    g = r[:, None] / n
    grads = [None] * len(Ws)
    grads[-1] = acts[-1].T @ g
    delta = g @ Ws[-1].T
    for i in range(len(Ws) - 2, -1, -1):              # backpropagation through the tanh layers
        delta = delta * (1 - acts[i + 1] ** 2)
        grads[i] = acts[i].T @ delta
        delta = delta @ Ws[i].T
    return 0.5 * np.mean(r**2), np.concatenate([gr.ravel() for gr in grads])


def sharpness(p, u, iters=20, eps=1e-4):
    """Largest Hessian eigenvalue by power iteration, warm-started from u."""
    u = u / np.linalg.norm(u)
    for _ in range(iters):
        hv = (loss_grad(p + eps * u)[1] - loss_grad(p - eps * u)[1]) / (2 * eps)
        lam, u = u @ hv, hv / np.linalg.norm(hv)
    return lam, u


p0 = np.concatenate([rng.normal(size=s) / np.sqrt(a) for (a, b), s in zip(shapes, sizes)])
steps = 4_000
print(f"network {widths}, {p0.size:,} parameters, {n} points; full-batch gradient descent for {steps:,} steps")
print("   step size   2/step   sharpness at start   peak (step)    mean over last 1,000 steps   "
      "final loss   steps where the loss rose")
with open("ch1_9_sharpness.csv", "w") as fh:
    fh.write("eta,step,sharpness,loss\n")
    for eta in [0.02, 0.05, 0.1]:
        p, u = p0.copy(), rng.normal(size=p0.size)
        log, rises, prev = [], 0, np.inf
        for k in range(steps + 1):
            L, g = loss_grad(p)
            rises += L > prev
            prev = L
            if k % 50 == 0:
                s, u = sharpness(p, u)
                log.append((k, s, L))
                fh.write(f"{eta},{k},{s:.3f},{L:.6f}\n")
            p -= eta * g
        ks, ss, _ = map(np.array, zip(*log))
        peak = ss.argmax()
        print(f"   {eta:9.2f}   {2 / eta:6.0f}   {ss[0]:18.2f}   {ss[peak]:5.2f} ({ks[peak]:5,d})   "
              f"{ss[ks >= steps - 1000].mean():26.2f}   {L:10.5f}   {rises:25,d}")
```

Output:

```text
network [10, 64, 64, 64, 1], 8,896 parameters, 500 points; full-batch gradient descent for 4,000 steps
   step size   2/step   sharpness at start   peak (step)    mean over last 1,000 steps   final loss   steps where the loss rose
        0.02      100                 5.27   25.72 (4,000)                        22.61      0.04580                           0
        0.05       40                 5.26   44.45 (2,750)                        40.22      0.00901                         358
        0.10       20                 5.27   24.05 (  750)                        20.08      0.00277                       1,226
```

![Sharpness climbs to 2/η and stays there: 20.08 for η = 0.1, 40.22 for η = 0.05. ch1_9_sharpness.csv from ch1_9_edge_of_stability.py · 3 step sizes, steps 0 to 4,000](images/09-3-sharpness-climbs-to-2-and-stays.png)

*ch1\_9\_sharpness.csv from ch1\_9\_edge\_of\_stability.py · 3 step sizes, steps 0 to 4,000*

All three runs start at sharpness 5.3 and sharpen. With η = 0.1 the sharpness overshoots to 24 by step 750, then settles at 20.08 on average over the last 1,000 steps, against 2/η = 20. The loss rose on 1,226 of the 4,000 steps, yet it fell from 0.35 to 0.0028, the lowest of the three runs. With η = 0.05 the plateau is 40.22, against 2/η = 40. With η = 0.02 the edge is at 100, the sharpness is still climbing at 25.7 when the run ends, and the loss never rose: that run is still in the classical regime. Damian, Nichani and Lee (2023) explain the plateau as *self-stabilization*. Once the iterate starts to oscillate along the sharpest direction, the third-order term of the loss pushes it toward regions of lower sharpness. Adaptive methods show an analogous edge, defined by the preconditioned sharpness (Cohen et al., 2022). A complete theory is still open, and it matters in practice: the step size does not merely have to fit the landscape, it shapes the landscape the optimizer ends up in.

### Sharp and flat minima

Keskar et al. (2017) found that large-batch training tends to converge to sharper minima that generalize worse, reviving the old idea that flat minima generalize better. Dinh et al. (2017) showed that this cannot be the whole story: rescaling the layers of a ReLU network changes its sharpness arbitrarily without changing the function it computes. *Sharpness-aware minimization* (SAM) minimizes the worst loss within a small ball around the weights and improves accuracy on many vision benchmarks (Foret et al., 2021). Yet a large study found that sharpness correlates only weakly with generalization in modern settings (Andriushchenko et al., 2023). Why SAM helps, if not through flatness, is an open question.

### The shape of the landscape

Neural network losses are nonconvex, but less hostile than that word suggests. In high dimensions most critical points with high loss are saddle points rather than poor local minima (Dauphin et al., 2014). Minima found by independent training runs are joined by simple curves along which the loss stays low (*mode connectivity*; Garipov et al., 2018; Draxler et al., 2018). Often a straight line works too, once the hidden units of one network are permuted to match the other (Entezari et al., 2022; Ainsworth, Hayase and Srinivasa, 2023). Hidden-unit permutations are a symmetry of every layered network, so each minimum comes with a vast number of equivalent copies.

### Lazy training and feature learning

In one infinite-width limit, gradient descent on a network behaves like kernel regression with a fixed kernel, the *neural tangent kernel* (Jacot, Gabriel and Hongler, 2018). The dynamics become linear, global convergence can be proved, and the features never change. Chizat, Oyallon and Bach (2019) named this regime *lazy training* and showed that it depends on the scaling, not on the width itself. Real networks learn features, and the μP parametrization of the L5 layer was derived from the infinite-width limit in which they still do (Yang and Hu, 2021). Optimization theory for that regime is far less complete than for the lazy one.

### New optimizers

- *Shampoo* (Gupta, Koren and Singer, 2018) preconditions each weight matrix with Kronecker factors built from the gradient's row and column statistics: a structured, non-diagonal approximation where Adam is diagonal. A distributed implementation won the external-tuning track of the first AlgoPerf competition, training about 28% faster than the NAdamW baseline, and Schedule-Free AdamW (Defazio et al., 2024), which needs no learning-rate schedule, won the self-tuning track (Kasimbeg et al., 2025).
- *Lion* (Chen et al., 2023) was found by automated program search. It steps by the sign of an interpolated momentum and keeps one state vector instead of Adam's two.
- *Muon* (Jordan et al., 2024) replaces the momentum of each weight matrix by the nearest orthogonal matrix, UVᵀ from its singular value decomposition, computed approximately with a few Newton–Schulz iterations. That makes it steepest descent in the spectral norm (Bernstein and Newhouse, 2024). Liu et al. (2025) scaled it to large language models, and a variant, MuonClip, was used to train the trillion-parameter Kimi K2.
- *Benchmarking* is the hard part. A comparison of fifteen optimizers on the same tasks found no method that consistently beat well-tuned Adam (Schmidt, Schneider and Hennig, 2021), and AlgoPerf was designed to fix the tuning protocol so that claims like those above can be checked.

### Open problems

- Why Adam beats SGD by a wide margin on transformers but not on convolutional networks. Candidate explanations include heavy-tailed gradient noise (Zhang et al., 2020) and Hessian blocks with very different curvature, which a single SGD step size cannot serve (Zhang et al., 2024).
- A theory of the edge of stability for general networks and for adaptive methods.
- How to transfer hyperparameters across depth, data size and training length, not just width, and which learning-rate schedules are optimal and why.
- Whether implicit bias can be characterized for deep nonlinear networks, where the solution gradient descent picks is known only in special cases.

## Summary

- Training a model is minimizing a loss. Gradient descent steps against the gradient; its speed is set by the condition number κ = L/μ, the ratio of the largest to the smallest curvature. On the quadratics of the Python layer it needed 57,565 steps at κ = 10,000, exactly as theory predicts.
- Momentum replaces κ by √κ: 953 steps for heavy ball and 919 for Nesterov on the same problem. Nesterov's method is provably optimal among first-order methods on smooth convex functions; heavy ball's guarantee holds only for quadratics.
- Newton's method uses curvature and converges quadratically near the optimum (7 iterations on the logistic regression), at O(d³) cost per step. L-BFGS approximates it from the last few gradient differences in O(md) memory and is the default for smooth, deterministic problems of moderate size.
- SGD trades exact gradients for cheap ones. A constant step stalls at a noise floor; a decaying step removes it. Adam rescales each coordinate and is robust to badly scaled features, where plain gradient descent stalls.
- Constraints enter through Lagrange multipliers and the KKT conditions; projected and proximal gradient methods handle simple constraint sets and nonsmooth regularizers. Duality turns the SVM into a problem over inner products, the origin of the kernel trick.
- The theory: O(1/k) and O(1/k²) for smooth convex problems, linear rates under strong convexity or the PL condition, O(1/√k) for SGD, and stationarity, not optimality, for nonconvex problems.
- At scale the optimizer is part of the memory budget (16 bytes per parameter for mixed-precision Adam), and production training adds warmup, decay, gradient clipping, loss scaling and careful hyperparameter search.
- Gradient methods do more than minimize: they choose among minima (minimum norm, maximum margin), and on neural networks they run at the edge of stability, with the sharpness pinned at 2/η.

## Cheat sheet

| Topic | Rule or formula |
| --- | --- |
| Gradient descent | θ ← θ − η∇L(θ); stable for η < 2/L; η = 1/L is the safe default |
| Condition number | κ = L/μ; GD needs O(κ log(1/ε)) steps, momentum O(√κ log(1/ε)) |
| Heavy ball | θ ← θ − η∇L(θ) + β(θ − θprev); Polyak's tuning η = 4/(√L + √μ)², β = ((√κ − 1)/(√κ + 1))² |
| Nesterov | gradient taken at the look-ahead point θ + β(θ − θprev); f − f\* ≤ 2L‖x₀ − x\*‖²/(k + 1)² |
| Adam | m ← β₁m + (1 − β₁)g, v ← β₂v + (1 − β₂)g², step −η m̂/(√v̂ + ε) with bias correction; AdamW decays weights directly |
| Newton | θ ← θ − H⁻¹∇L; quadratic convergence near the optimum; O(d³) per step |
| L-BFGS | last m pairs (s, y), secant condition Hs = y, two-loop recursion in O(md) |
| SGD | unbiased noisy gradient; constant step → noise floor; decay or averaging → O(1/√k) convex, O(1/k) strongly convex |
| Nonconvex | min ‖∇f‖² ≤ 2L(f(x₀) − f\*)/k for GD with step 1/L |
| PL condition | ½‖∇f‖² ≥ μ(f − f\*) gives linear convergence without convexity |
| Lower bound | any first-order method: f − f\* ≥ 3L‖x₀ − x\*‖²/(32(k + 1)²) in the worst case |
| KKT | stationarity, primal and dual feasibility, complementary slackness λᵢgᵢ(x) = 0 |
| Duality | weak: d\* ≤ p\* always; strong: d\* = p\* for convex problems under Slater's condition |
| Projection | x ← Π(x − η∇f): clip for a box, rescale for a ball, sort for the simplex |
| Memory | mixed-precision Adam: 16 bytes per parameter; ZeRO stage 3 divides it by the number of workers |
| Large batch | scale the step size linearly with the batch, with warmup; returns diminish beyond the critical batch size |
| Tuning | learning rate first; random search over grid search; early stopping of bad trials (Hyperband, ASHA) |
| Edge of stability | full-batch GD on networks: sharpness rises to about 2/η and stays there |

## Exercises

1. **L2.** Gradient descent minimizes f(x) = ½(x₁² + 25x₂²). Find the largest step size for which it converges, the best fixed step size, the contraction factor that step achieves, and the number of steps needed to shrink the error a millionfold.
2. **L2.** Which of these are convex: |x|, x³ on the whole real line, max(0, 1 − x), log(1 + eˣ), and x₁x₂ on the plane?
3. **L2.** In section 4 of the Python layer, dividing five features by 100 raised the condition number of XᵀX/n from 16 to 145,389. Explain why, and give two remedies.
4. **L3.** Compute Polyak's heavy-ball parameters for μ = 1 and L = 100, and compare the contraction factor per step with that of gradient descent at its best step size.
5. **L3.** Project v = (0.5, 1.2, −0.3) onto the probability simplex with the sort-based algorithm of the Python layer.
6. **L3.** Minimize x² + y² subject to x + 2y = 5 with a Lagrange multiplier. Then check that the multiplier gives the rate at which the optimal value changes when the 5 is changed.
7. **L3.** Choose an optimizer for each case and justify it: (a) logistic regression with 50,000 features, trained full-batch on one machine; (b) pretraining a transformer; (c) a smooth 200-variable problem whose Hessian is cheap to compute.
8. **L4.** Show that on f(x) = ½xᵀAx, gradient descent with step 1/L multiplies f by at most (1 − 1/κ)² per step. Why is this better than the PL bound (1 − 1/κ)?
9. **L4.** Prove weak duality: d(λ, ν) ≤ f(x) for every feasible x and every λ ≥ 0.
10. **L4.** How many steps guarantee f(xₖ) − f\* ≤ 10⁻⁶ L‖x₀ − x\*‖² for gradient descent and for Nesterov's method, and how many does the lower bound say any first-order method may need?
11. **L4.** Run the Rust `lbfgs` on two-dimensional Rosenbrock with memory 1, 3, 5, 10 and 30. Report iterations and gradient evaluations, and explain the pattern.
12. **L5.** Estimate the model-state memory for a 70-billion-parameter model trained with mixed-precision Adam: in total, per GPU with ZeRO stage 3 over 512 GPUs, and in total with 8-bit optimizer states.
13. **L5.** A ResNet trains well with step size 0.1 at batch 256. What step size does the linear scaling rule give at batch 8,192, and what else must change?
14. **L5.** Explain why fp16 training needs loss scaling and bfloat16 training does not.
15. **L6.** Show that gradient descent on underdetermined least squares, started at w₀, converges to X⁺y + (I − X⁺X)w₀. Check the formula against the random-start run of the Python layer.
16. **L6.** Predict the sharpness plateau of the edge-of-stability script for η = 0.2, then run it with `for eta in [0.2]` and compare.

**Answer sketches.**

1. L = 25 and μ = 1, so the step must be below 2/25 = 0.08. The best step is 2/(L + μ) = 1/13, which makes both eigen-directions contract by 12/13 ≈ 0.923 per step. A millionfold reduction takes ln(10⁶)/ln(13/12) ≈ 172.6, so 173 steps.
2. Convex: |x|, max(0, 1 − x) and log(1 + eˣ), whose second derivative is σ(x)(1 − σ(x)) > 0. Not convex: x³, whose second derivative 6x is negative for x < 0, and x₁x₂, whose Hessian \[\[0, 1\], \[1, 0\]\] has eigenvalues ±1.
3. Dividing a feature by 100 divides its column of X by 100 and its entries of XᵀX/n by 10,000, so those directions become almost flat while the others keep their curvature. Standardize every feature to zero mean and unit variance, or use a per-coordinate method such as Adam (which reached a gap of 3 × 10⁻⁹ where gradient descent stalled at 0.1).
4. η = 4/(10 + 1)² = 4/121 ≈ 0.0331 and β = (9/11)² ≈ 0.669, giving a factor 9/11 ≈ 0.818 per step, against 99/101 ≈ 0.980 for gradient descent. The Rust test confirms the consequence: 83 iterations against 576.
5. Sorted: 1.2, 0.5, −0.3, with cumulative sums 1.2, 1.7, 1.4. The test uⱼ · j > (cumulative sum − 1) holds for j = 1 and 2 and fails for j = 3, so θ = (1.7 − 1)/2 = 0.35 and x = max(v − 0.35, 0) = (0.15, 0.85, 0).
6. With ℒ = x² + y² + ν(x + 2y − 5), stationarity gives x = −ν/2 and y = −ν, and the constraint gives ν = −2, so (x, y) = (1, 2) with value 5. With b in place of 5 the optimal value is b²/5, whose derivative at b = 5 is 2 = −ν.
7. (a) L-BFGS: smooth, deterministic and moderate in size, the case scikit-learn's default covers. (b) AdamW with warmup and decay: stochastic gradients, badly scaled directions and billions of parameters rule out quasi-Newton methods. (c) Newton's method with a line search or trust region: d = 200 makes the O(d³) solve trivial and gives quadratic convergence.
8. In the eigenbasis each component is multiplied by 1 − λᵢ/L, which lies between 0 and 1 − 1/κ, and f = ½Σλᵢxᵢ² is multiplied by at most (1 − 1/κ)². The PL argument uses only the guaranteed decrease of one step, so it must cover every PL function, not just quadratics with their exactly linear dynamics.
9. For feasible x and λ ≥ 0, each λᵢgᵢ(x) ≤ 0 and Ax − b = 0, so the Lagrangian at x is at most f(x). The infimum over all x is no larger than the value at this x.
10. Gradient descent: L‖x₀ − x\*‖²/(2k) ≤ 10⁻⁶L‖x₀ − x\*‖² needs k ≥ 500,000. Nesterov: 2/(k + 1)² ≤ 10⁻⁶ needs k ≥ 1,414. Lower bound: 3/(32(k + 1)²) > 10⁻⁶ as long as k ≤ 305, so some function forces at least 306 steps.
11. Iterations and gradients: 66 and 109 with memory 1 (stopping on stalled progress at f ≈ 9 × 10⁻¹⁶), 42 and 57 with 3, 41 and 54 with 5, 46 and 56 with 10, 44 and 55 with 30. In two dimensions two curvature pairs already span the space, so memory beyond about 3 changes nothing. In high dimensions, more pairs capture more of the spectrum.
12. 16 × 70 × 10⁹ bytes = 1.12 TB in total. ZeRO stage 3 over 512 GPUs leaves 1.12 TB/512 ≈ 2.19 GB per GPU, plus activations. With 8-bit states, 10 bytes per parameter is 700 GB in total.
13. 0.1 × 8,192/256 = 3.2, with a gradual warmup over the first epochs (five in Goyal et al., 2017), and the decay schedule rescaled to the new number of steps.
14. fp16 has 5 exponent bits: its smallest normal number is about 6 × 10⁻⁵, and gradients below about 6 × 10⁻⁸ become zero. bfloat16 keeps fp32's 8 exponent bits, so it has the same range as fp32 and loses only precision.
15. Write w = wᵣ + wₙ with wᵣ in the row space and wₙ in the null space of X. Gradients lie in the row space, so wₙ stays (I − X⁺X)w₀, and wᵣ converges to the unique row-space solution X⁺y. The two parts are orthogonal, so the norm satisfies 9.2688² ≈ 0.5217² + 9.25², and the distance to the minimum-norm solution is the null-space part, which the run printed as 9.3.
16. The plateau should sit at 2/0.2 = 10. One run gave a peak of 14.13 at step 200, a mean of 10.02 over the last 1,000 steps, a final loss of 0.00074 and 1,560 steps on which the loss rose.

## Interview questions

**L2. Why does feature scaling speed up gradient descent?** The step size must stay below 2 over the largest curvature, and progress along the flattest direction is proportional to its curvature, so the number of steps grows with their ratio, the condition number. Features on very different scales give very different curvatures. Standardizing brings the condition number down, often by orders of magnitude.

**L2. How do you recognize a learning rate that is too large or too small?** Too large: the loss oscillates, grows or becomes NaN. Too small: the loss falls smoothly but slowly and plateaus early. A learning-rate range test, or a sweep over powers of 3 or 10, finds the region quickly.

**L3. What does momentum do, and why does it help?** It accumulates past gradients, so steps along consistent directions build up speed while oscillations across a narrow valley cancel. On a quadratic it turns the dependence on the condition number κ into a dependence on √κ.

**L3. When would you use Adam, and when SGD with momentum?** Adam is the default for transformers and for problems with badly scaled or sparse gradients, and it needs less tuning. Well-tuned SGD with momentum remains competitive for many convolutional networks and uses half the optimizer memory.

**L3. Why isn't L-BFGS used to train large neural networks?** Its curvature pairs need consistent gradients, and mini-batch noise corrupts them. Its line search needs extra function evaluations, and it stores 2m vectors the size of the model. It shines on smooth, deterministic, moderate-size problems.

**L3. State the KKT conditions.** Stationarity of the Lagrangian, primal feasibility, dual feasibility (λ ≥ 0) and complementary slackness (λᵢgᵢ(x) = 0). For convex problems satisfying Slater's condition they are necessary and sufficient.

**L4. What are the convergence rates of gradient descent?** For L-smooth convex functions f − f\* = O(1/k); with strong convexity or the PL condition the rate is linear, (1 − 1/κ)ᵏ; for nonconvex functions it finds ‖∇f‖ ≤ ε in O(1/ε²) steps. Nesterov's method improves the convex rates to O(1/k²) and (1 − 1/√κ)ᵏ, which match the lower bounds.

**L4. What does SGD's O(1/√k) rate mean in practice?** Gradient noise, not curvature, limits progress, so acceleration helps little once the noise dominates. Reaching high precision requires decaying the step size, averaging the iterates or growing the batch.

**L5. How much memory does Adam need for a 7-billion-parameter model?** In mixed precision, 16 bytes per parameter of model state, 112 GB, before activations. ZeRO or FSDP partitions the state, gradients and parameters across data-parallel workers; 8-bit optimizers or Adafactor shrink the state itself.

**L5. Why warm up the learning rate?** Early on, Adam's second-moment estimates rest on few gradients and the curvature is unknown, so large steps can diverge. Warmup is also part of the linear scaling rule for large batches.

**L5. Gradient clipping and loss scaling: what problem does each solve?** Clipping bounds the step when the gradient norm explodes. Loss scaling keeps small fp16 gradients from underflowing to zero. They address opposite ends of the range.

**L6. What is the implicit bias of gradient descent?** When many minimizers exist, the algorithm picks one: the minimum-norm solution for least squares started at zero, the max-margin direction for separable logistic regression. The choice of optimizer is therefore part of the model.

**L6. What is the edge of stability?** Full-batch gradient descent on neural networks raises the sharpness until it reaches 2/η, then keeps it there while the loss decreases non-monotonically. Classical analysis assumes the sharpness stays below 2/η throughout.

**L6. Do flat minima generalize better?** Sometimes, but sharpness depends on the parametrization, and recent large studies find only a weak correlation with generalization. SAM, which seeks flat regions, often helps, and why it helps is not settled.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Gabriel Goh, ["Why Momentum Really Works"](https://distill.pub/2017/momentum/), Distill (2017) | Interactive explanation of conditioning and momentum on quadratics |
| L3 | Sebastian Ruder, ["An overview of gradient descent optimization algorithms"](https://arxiv.org/abs/1609.04747) (2016) | Short tour of momentum, Adagrad, RMSProp and Adam |
| L3–L4 | Stephen Boyd and Lieven Vandenberghe, [*Convex Optimization*](https://web.stanford.edu/~boyd/cvxbook/) (2004, free PDF) | The standard text on convexity, duality and KKT |
| L4 | Sébastien Bubeck, ["Convex Optimization: Algorithms and Complexity"](https://arxiv.org/abs/1405.4980) (2015) | Compact proofs of the rates and lower bounds of the L4 layer |
| L4 | Léon Bottou, Frank Curtis and Jorge Nocedal, ["Optimization Methods for Large-Scale Machine Learning"](https://arxiv.org/abs/1606.04838) (2018) | SGD theory and practice, noise reduction and second-order methods |
| L5 | Priya Goyal et al., ["Accurate, Large Minibatch SGD: Training ImageNet in 1 Hour"](https://arxiv.org/abs/1706.02677) (2017) | The linear scaling rule and warmup, with careful experiments |
| L5 | Samyam Rajbhandari et al., ["ZeRO: Memory Optimizations Toward Training Trillion Parameter Models"](https://arxiv.org/abs/1910.02054) (2020) | Where optimizer memory goes and how partitioning removes it |
| L5 | Varun Godbole et al., [*Deep Learning Tuning Playbook*](https://github.com/google-research/tuning_playbook) | A practical process for tuning optimizers and schedules |
| L6 | Daniel Soudry et al., ["The Implicit Bias of Gradient Descent on Separable Data"](https://arxiv.org/abs/1710.10345) (2018) | The max-margin result behind section 6 of the Python layer |
| L6 | Jeremy Cohen et al., ["Gradient Descent on Neural Networks Typically Occurs at the Edge of Stability"](https://arxiv.org/abs/2103.00065) (2021) | The phenomenon reproduced in the L6 layer, across many architectures |
| L6 | Priya Kasimbeg et al., ["Accelerating Neural Network Training: An Analysis of the AlgoPerf Competition"](https://arxiv.org/abs/2502.15015) (2025) | How to compare optimizers fairly, and which ones won |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.8 Statistics and inference](08-statistics-and-inference.md) · [1.10 Information theory →](10-information-theory.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
