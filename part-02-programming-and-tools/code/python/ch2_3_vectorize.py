"""Chapter 2.3: reductions along axes, and 2.1's training loop vectorized."""

import time

import numpy as np

# 1. Element-wise operations and reductions
m = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
print("1. m * 10 =", (m * 10).tolist(), "| np.sqrt(m)[0] =", np.sqrt(m)[0].round(3))
print(
    "   sum all:",
    m.sum(),
    "| axis=0 (down columns):",
    m.sum(axis=0),
    "| axis=1 (along rows):",
    m.sum(axis=1),
)
print("   mean per column:", m.mean(axis=0), "| argmax per row:", m.argmax(axis=1))

# 2. One gradient step for F = w * C + b: Python loop against arrays
rng = np.random.default_rng(0)
n = 1_000_000
c = rng.uniform(-20.0, 40.0, n)
f = 1.8 * c + 32.0
x = (c - c.mean()) / c.std()  # standardized input, as in 2.2
x_list, f_list = x.tolist(), f.tolist()


def step_loop(w: float, b: float, lr: float) -> tuple[float, float]:
    grad_w = grad_b = 0.0
    for xi, yi in zip(x_list, f_list):
        err = w * xi + b - yi
        grad_w += 2 * err * xi
        grad_b += 2 * err
    return w - lr * grad_w / n, b - lr * grad_b / n


def step_numpy(w: float, b: float, lr: float) -> tuple[float, float]:
    err = w * x + b - f
    return w - lr * 2 * float(err @ x) / n, b - lr * 2 * float(err.mean())


start = time.perf_counter()
w_loop, b_loop = step_loop(0.0, 0.0, 0.1)
t_loop = time.perf_counter() - start
start = time.perf_counter()
w_np, b_np = step_numpy(0.0, 0.0, 0.1)
t_np = time.perf_counter() - start
print(f"2. one step on {n:,} examples: loop {t_loop:.3f} s, numpy {t_np * 1000:.1f} ms")
print(f"   same result: w {w_loop:.6f} vs {w_np:.6f}, b {b_loop:.6f} vs {b_np:.6f}")

# 3. Train to convergence with the vectorized step
w, b = 0.0, 0.0
start = time.perf_counter()
for _ in range(100):
    w, b = step_numpy(w, b, 0.1)
elapsed = time.perf_counter() - start
mse = float(np.mean((w * x + b - f) ** 2))
print(f"3. 100 full-batch steps in {elapsed:.2f} s: MSE {mse:.2e}")
print(
    f"   in Celsius units: F = {w / c.std():.4f} * C + {b - w * c.mean() / c.std():.4f}"
)
