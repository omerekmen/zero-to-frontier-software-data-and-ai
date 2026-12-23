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
