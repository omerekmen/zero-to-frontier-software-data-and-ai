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
