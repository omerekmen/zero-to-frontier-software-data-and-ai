"""Chapter 1.1 Math warm-up: every idea in the chapter as a few lines of Python.

Run:  python3 ch1_1_warmup.py
Needs only the standard library and NumPy.
"""
import math

import numpy as np

# --- 1. Numbers and sets -------------------------------------------------
labels = {0, 1}                      # the label set of a yes/no problem
classes = set(range(1, 11))          # {1, ..., 10}, e.g. ten digit classes
print("1 in labels:", 1 in labels, "| 7 in classes:", 7 in classes)
print("union:", labels | {2}, "| intersection:", labels & {1, 2})


def in_unit_interval(p):
    """Is p in the closed interval [0, 1], where probabilities live?"""
    return 0.0 <= p <= 1.0


print("0.3 in [0,1]:", in_unit_interval(0.3), "| 1.2 in [0,1]:", in_unit_interval(1.2))
print("learning rate 3e-4 =", 3e-4)

# --- 2. Functions ---------------------------------------------------------


def linear(x, a=2.0, b=-1.0):
    return a * x + b


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def relu(x):
    return max(0.0, x)


print("\n   x  linear  square   |x|    exp(x)  sigmoid  relu")
for x in [-2, -1, 0, 1, 2]:
    print(f"{x:4d} {linear(x):7.1f} {x**2:7.1f} {abs(x):5.1f} {math.exp(x):9.4f} "
          f"{sigmoid(x):8.4f} {relu(x):5.1f}")

# Composition: a tiny "network" is relu after linear, then sigmoid.
x = 1.5
print("\nsigmoid(relu(linear(1.5))) =", round(sigmoid(relu(linear(x))), 4))

# --- 3. Exponents and logarithms -----------------------------------------
print("\ne =", math.e, "| (1 + 1/n)^n for n = 10, 1000, 1e6:",
      [round((1 + 1 / n) ** n, 6) for n in (10, 1000, 10**6)])
print("log(e) =", math.log(math.e), "| log2(8) =", math.log2(8), "| log10(1000) =", math.log10(1000))
print("log(6) =", round(math.log(6), 6), "= log(2) + log(3) =", round(math.log(2) + math.log(3), 6))

probs = [0.01] * 200                 # 200 independent events, each with probability 0.01
print("\nproduct of 200 probabilities of 0.01:", math.prod(probs))
print("sum of their logs:", round(sum(math.log(p) for p in probs), 3))
print("smallest normal float:", np.finfo(float).tiny, "| smallest subnormal:", np.finfo(float).smallest_subnormal)

# --- 4. Sums and products -------------------------------------------------
n = 100
print("\nsum 1..100 =", sum(range(1, n + 1)), "| Gauss n(n+1)/2 =", n * (n + 1) // 2)
r, k = 0.9, 50
print("geometric sum of 0.9^i, i=0..49:", round(sum(r**i for i in range(k)), 6),
      "| formula (1 - r^k)/(1 - r):", round((1 - r**k) / (1 - r), 6))

y_true = [3.0, 5.0, 2.5, 7.0]
y_pred = [2.5, 5.0, 4.0, 8.0]
mse_loop = 0.0
for yt, yp in zip(y_true, y_pred):
    mse_loop += (yt - yp) ** 2
mse_loop /= len(y_true)
mse_sum = sum((yt - yp) ** 2 for yt, yp in zip(y_true, y_pred)) / len(y_true)
mse_np = np.mean((np.array(y_true) - np.array(y_pred)) ** 2)
print("MSE three ways:", mse_loop, mse_sum, float(mse_np))

# --- 5. Worked example: the logistic (binary cross-entropy) loss ---------
w, b = 2.0, -1.0
xs = [0.0, 1.0, 2.0]
ys = [0, 1, 1]
total = 0.0
print("\n  x  y     z   sigma(z)  loss term")
for xi, yi in zip(xs, ys):
    z = w * xi + b
    p = sigmoid(z)
    term = -(yi * math.log(p) + (1 - yi) * math.log(1 - p))
    total += term
    print(f"{xi:3.0f} {yi:2d} {z:5.1f} {p:9.4f} {term:10.4f}")
print(f"mean loss L = {total / len(xs):.4f}")

# --- 6. Rows for the chapter's function-gallery chart --------------------
grid = [round(-3 + 0.25 * i, 2) for i in range(25)]
rows = []
for xv in grid:
    rows.append(("sigmoid", xv, round(sigmoid(xv), 4)))
    rows.append(("relu", xv, round(relu(xv), 4)))
    rows.append(("exp", xv, round(math.exp(xv), 4)))
for xv in [0.05, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0]:
    rows.append(("log", xv, round(math.log(xv), 4)))
print("\nchart rows:", len(rows))
