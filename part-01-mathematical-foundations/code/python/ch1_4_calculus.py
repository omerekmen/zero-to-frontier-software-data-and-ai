"""Chapter 1.4 Calculus: derivatives, the chain rule, Taylor series, integrals, gradients.

Run:  python3 ch1_4_calculus.py
Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, SymPy 1.14.0.
"""
import math

import numpy as np
import sympy as sp
from scipy.integrate import quad

np.set_printoptions(precision=6, suppress=True)

# --- 1. The derivative as a limit of slopes ---------------------------------
f = lambda x: x**2  # noqa: E731
print("slope of x^2 between 3 and 3+h:")
for h in (0.1, 0.01, 0.001):
    print(f"  h = {h:<6} -> {(f(3 + h) - f(3)) / h:.4f}")

# --- 2. Symbolic derivatives of the functions ML uses -------------------------
x, z, w, b, y = sp.symbols("x z w b y", real=True)
sigma = 1 / (1 + sp.exp(-z))
print("\nd/dz sigmoid  =", sp.simplify(sp.diff(sigma, z)),
      "| equals sigma(1 - sigma):", sp.simplify(sp.diff(sigma, z) - sigma * (1 - sigma)) == 0)
print("d/dz tanh     =", sp.simplify(sp.diff(sp.tanh(z), z)))
print("d/dz softplus =", sp.simplify(sp.diff(sp.log(1 + sp.exp(z)), z)), "(the sigmoid)")
p = sigma
logloss = -(y * sp.log(p) + (1 - y) * sp.log(1 - p))
print("d/dz log-loss =", sp.simplify(sp.diff(logloss, z)), "(that is, sigma(z) - y)")
L = (1 / (1 + sp.exp(-(w * x + b))) - y) ** 2
dL_dw = sp.diff(L, w)
print("dL/dw for L = (sigma(wx + b) - y)^2 at w=2, b=-1, x=1, y=1:",
      round(float(dL_dw.subs({w: 2, b: -1, x: 1, y: 1})), 6))

# --- 3. Finite differences: truncation error versus rounding error ----------
true = math.e                     # derivative of exp at x = 1
print("\n   h        forward error   central error")
fd_rows = []
for k in range(1, 16):
    h = 10.0**-k
    fwd = (math.exp(1 + h) - math.exp(1)) / h
    cen = (math.exp(1 + h) - math.exp(1 - h)) / (2 * h)
    ef, ec = abs(fwd - true), abs(cen - true)
    fd_rows.append((k, ef, ec))
    print(f"  1e-{k:<2}   {ef:.2e}        {ec:.2e}")
best_f = min(fd_rows, key=lambda r: r[1])
best_c = min(fd_rows, key=lambda r: r[2])
print(f"best h: forward 1e-{best_f[0]} (error {best_f[1]:.1e}), central 1e-{best_c[0]} (error {best_c[2]:.1e})")

# --- 4. Gradient descent in one dimension -------------------------------------
g = lambda v: (v - 3) ** 2 + 1        # noqa: E731  minimum value 1 at v = 3
dg = lambda v: 2 * (v - 3)            # noqa: E731
for lr in (0.1, 0.9, 1.1):
    v, path = 0.0, []
    for _ in range(6):
        v = v - lr * dg(v)
        path.append(round(v, 4))
    print(f"\nlearning rate {lr}: w after each of 6 steps {path}", end="")
print()

# --- 5. Newton's method: square root of 2 -------------------------------------
r = 1.0
print("\nNewton on x^2 - 2 = 0:")
for i in range(5):
    r = r - (r * r - 2) / (2 * r)
    print(f"  step {i + 1}: {r:.15f}  error {abs(r - math.sqrt(2)):.1e}")

# --- 6. Taylor polynomials ----------------------------------------------------
xv = 0.5
print(f"\nTaylor polynomials of exp at 0, evaluated at {xv}:")
approx = 0.0
for n in range(6):
    approx += xv**n / math.factorial(n)
    print(f"  order {n}: {approx:.6f}  error {abs(approx - math.exp(xv)):.1e}")
print(f"log(1 + 0.1) = {math.log1p(0.1):.6f}; x - x^2/2 = {0.1 - 0.1**2 / 2:.6f}")

# --- 7. Integrals ---------------------------------------------------------------
print("\nintegral of x^2 on [0, 1] (exact 1/3):")
for n in (10, 100, 1000):
    xs = np.linspace(0, 1, n + 1)
    left = np.sum(xs[:-1] ** 2) / n
    trap = np.trapezoid(xs**2, xs)
    print(f"  n = {n:<5} left Riemann sum {left:.6f}   trapezoid {trap:.6f}")
val, err = quad(lambda t: math.exp(-t * t), -np.inf, np.inf)
print(f"Gaussian integral: quad {val:.10f}, sqrt(pi) {math.sqrt(math.pi):.10f}")
rng = np.random.default_rng(0)
samples = rng.normal(size=100_000)
print(f"Monte Carlo E[X^2] for X ~ N(0,1) with 100,000 samples: {np.mean(samples**2):.4f} (exact 1)")

# --- 8. Partial derivatives and the gradient ----------------------------------
F = lambda v: v[0] ** 2 + 3 * v[1] ** 2   # noqa: E731


def num_grad(func, v, h=1e-5):
    grad = np.zeros_like(v)
    for i in range(v.size):
        e = np.zeros_like(v)
        e[i] = h
        grad[i] = (func(v + e) - func(v - e)) / (2 * h)
    return grad


pt = np.array([1.0, 1.0])
gr = num_grad(F, pt)
u_dir = np.array([1.0, 1.0]) / math.sqrt(2)
print(f"\ngradient of x^2 + 3y^2 at (1, 1): numeric {gr}, exact [2, 6]")
print(f"directional derivative along (1,1)/sqrt2: {gr @ u_dir:.4f}; "
      f"steepest rate = |gradient| = {np.linalg.norm(gr):.4f}")

# --- 9. Gradient check for logistic regression ----------------------------------
Xd = rng.normal(size=(50, 5))
yd = (rng.random(50) < 0.5).astype(float)
wv = rng.normal(size=5)


def loss(wvec):
    zz = Xd @ wvec
    return np.mean(np.logaddexp(0, zz) - yd * zz)      # stable form of the log-loss


def grad(wvec):
    pp = 1 / (1 + np.exp(-(Xd @ wvec)))
    return Xd.T @ (pp - yd) / len(yd)


ga, gn = grad(wv), num_grad(loss, wv)
rel = np.linalg.norm(ga - gn) / np.linalg.norm(ga + gn)
print(f"\ngradient check, logistic loss: relative error {rel:.1e}")

# --- 10. Vanishing gradients and a stable log-sigmoid ---------------------------
zs = np.linspace(-10, 10, 2001)
sig = 1 / (1 + np.exp(-zs))
print(f"\nmax of sigmoid'(z) = {np.max(sig * (1 - sig)):.4f}; product over 10 layers <= {0.25**10:.1e}")
zbig = -800.0
with np.errstate(over="ignore", divide="ignore"):
    naive = np.log(1 / (1 + np.exp(-zbig)))
stable = -np.logaddexp(0, -zbig)
print(f"log sigmoid(-800): naive {naive}, stable {stable}")

# --- 11. Rows for the chapter's tangent chart -------------------------------------
xs = np.round(np.arange(-0.5, 2.5001, 0.1), 2)
secants = [(f(x2) - f(1.0)) / (x2 - 1.0) for x2 in (2.0, 1.5)]
print(f"\ntangent chart: {xs.size} points of x^2 on [{xs[0]}, {xs[-1]}]; tangent slope at 1 is 2; "
      f"secant slopes from 1 to 2 and to 1.5: {secants}")

# --- 12. Worked example: gradient of the logistic loss from chapter 1.1 -----------
xs1 = np.array([0.0, 1.0, 2.0])
ys1 = np.array([0.0, 1.0, 1.0])


def loss1(params):
    wq, bq = params
    zz = wq * xs1 + bq
    return np.mean(np.logaddexp(0, zz) - ys1 * zz)


wq, bq = 2.0, -1.0
pq = 1 / (1 + np.exp(-(wq * xs1 + bq)))
grad_w = np.mean((pq - ys1) * xs1)
grad_b = np.mean(pq - ys1)
print(f"\nworked example: p = {np.round(pq, 4)}, p - y = {np.round(pq - ys1, 4)}")
print(f"  dL/dw = {grad_w:.6f}, dL/db = {grad_b:.6f}; numeric {num_grad(loss1, np.array([wq, bq]))}")
step = np.array([wq, bq]) - 1.0 * np.array([grad_w, grad_b])
print(f"  loss {loss1(np.array([wq, bq])):.4f} -> {loss1(step):.4f} after one step with learning rate 1 "
      f"(w = {step[0]:.4f}, b = {step[1]:.4f})")
