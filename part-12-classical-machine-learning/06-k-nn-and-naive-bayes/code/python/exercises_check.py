"""The numbers in the exercise answer sketches."""

from fractions import Fraction
from math import log, sqrt

import numpy as np
from scipy.special import ndtr

# Exercise 4: 5-NN on the fruit data, raw and standardized
X = np.array(
    [[7.0, 150.0], [7.4, 170.0], [6.8, 140.0], [6.0, 175.0], [6.2, 190.0], [5.8, 165.0]]
)
y = np.array(["apple", "apple", "apple", "pear", "pear", "pear"])
q = np.array([6.9, 168.0])
Z, qz = (X - X.mean(0)) / X.std(0), (q - X.mean(0)) / X.std(0)
for name, data, query in (("raw", X, q), ("standardized", Z, qz)):
    near = y[np.argsort(np.sqrt(((data - query) ** 2).sum(1)))[:5]]
    print(f"ex4 {name}: 5 nearest {near.tolist()}")

# Exercise 5: 'win lunch' with alpha = 1 (counts from the worked example)
spam = {"free": 2, "money": 2, "now": 1, "prize": 1, "win": 1}
ham = {"free": 1, "lunch": 2, "meeting": 2, "now": 1, "tomorrow": 2}
V = 8
s = Fraction(2, 5) * Fraction(spam.get("win", 0) + 1, 7 + V)
s *= Fraction(spam.get("lunch", 0) + 1, 7 + V)
h = Fraction(3, 5) * Fraction(ham.get("win", 0) + 1, 8 + V)
h *= Fraction(ham.get("lunch", 0) + 1, 8 + V)
print(
    f"ex5: spam {s} = {float(s):.5f}, ham {h} = {float(h):.5f}, P(spam) = {float(s / (s + h)):.4f}"
)

# Exercise 6: Bernoulli weights for one word
t1, t0 = 0.3, 0.05
present = log(t1 / t0)
absent = log((1 - t1) / (1 - t0))
print(
    f"ex6: present adds {present:.4f}, absent adds {absent:.4f}, w_j = {present - absent:.4f}"
)

# Exercise 9: neighbours needed for a standard error of 0.05 at eta = 0.3
k = 0.3 * 0.7 / 0.05**2
print(f"ex9: k >= {k:.1f}")

# Exercise 10: asymptotic 1-NN error for two distributions of eta
for label, etas, probs in (
    ("constant 0.2", [0.2], [1.0]),
    ("0.1 or 0.4", [0.1, 0.4], [0.5, 0.5]),
):
    e, p = np.array(etas), np.array(probs)
    r_star = (p * np.minimum(e, 1 - e)).sum()
    r1 = (p * 2 * e * (1 - e)).sum()
    print(
        f"ex10 {label}: R* = {r_star:.4f}, R_1NN = {r1:.4f}, bound {2 * r_star * (1 - r_star):.4f}"
    )

# Exercise 11: relative spread of squared distances, uniform coordinates
mean_z = Fraction(1, 6)  # E(X - Q)^2 for X, Q ~ U(0, 1)
var_z = Fraction(1, 15) - mean_z**2  # E(X - Q)^4 = 1/15
rel = sqrt(var_z) / mean_z
print(f"ex11: Var per coordinate {var_z}, relative sd {rel:.4f} / sqrt(d)")
for d in (10, 100, 1000):
    print(f"      d = {d:4}: {rel / sqrt(d):.4f}")

# Exercise 12: the asymptotic error of naive Bayes in gen_vs_disc.py section 3b
D, SHIFT, COPIES, NOISE = 10, 0.4, 8, 0.1
n_feat = D + 2 * COPIES
B = np.zeros((n_feat, D))  # each feature as a combination of the 10 originals ...
B[:D, :D] = np.eye(D)
for c in range(COPIES):
    B[D + c, 0] = 1.0  # first feature repeated
    B[D + COPIES + c, 1] = 1.0  # second feature repeated
cov = B @ B.T + np.diag([0.0] * D + [NOISE**2] * (2 * COPIES))  # ... plus noise
delta = B @ np.full(D, SHIFT)  # difference of class means
w_nb = delta / np.diag(cov)  # naive Bayes: each feature on its own
w_lr = np.linalg.solve(cov, delta)  # the best linear rule (Fisher)


def error(w: np.ndarray) -> float:
    return float(ndtr(-(w @ delta) / (2 * sqrt(w @ cov @ w))))


print(f"ex12: naive Bayes limit {error(w_nb):.4f}, best linear rule {error(w_lr):.4f}")

# Exercise 13: memory for 50 million 512-dimensional vectors
n, d = 50_000_000, 512
print(f"ex13: float32 {n * d * 4 / 1e9:.1f} GB, PQ 64 bytes {n * 64 / 1e9:.1f} GB")

# Exercise 14: prior shift from 50% to 10% spam
print(f"ex14: log-odds shift {log(0.1 / 0.9) - log(0.5 / 0.5):.4f}")
