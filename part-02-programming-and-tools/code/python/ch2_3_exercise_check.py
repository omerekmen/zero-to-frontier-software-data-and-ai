"""Chapter 2.3: checks for the answer sketches to the exercises."""

import time

import numpy as np

# Exercise 1: views and copies
a = np.arange(10)
b = a[2:5]
b[:] = 0
print("1. after b[:] = 0:", a.tolist())
c = a[[6, 7, 8]]
c[:] = 7
print("   after c[:] = 7:", a.tolist())

# Exercise 2: vectorize a conditional comprehension
rng = np.random.default_rng(0)
x = rng.normal(size=1_000_000)
xs = x.tolist()
start = time.perf_counter()
looped = [v**2 if v > 0 else 0.0 for v in xs]
t_loop = time.perf_counter() - start
start = time.perf_counter()
vectorized = np.where(x > 0, x**2, 0.0)
t_vec = time.perf_counter() - start
print(
    f"2. equal: {np.allclose(looped, vectorized)} | loop {t_loop * 1000:.0f} ms, np.where {t_vec * 1000:.1f} ms"
)

# Exercise 3: the (n, 1) against (n,) bug
y = rng.normal(size=1000)
pred = (y + rng.normal(scale=0.1, size=1000)).reshape(-1, 1)
wrong = ((pred - y) ** 2).mean()
right = ((pred.ravel() - y) ** 2).mean()
print(
    f"3. (pred - y).shape = {(pred - y).shape} | wrong MSE {wrong:.4f} | right MSE {right:.4f}"
)

# Exercise 4: row-wise softmax with keepdims
z = rng.normal(size=(4, 5)) * 10
e = np.exp(z - z.max(axis=1, keepdims=True))
p = e / e.sum(axis=1, keepdims=True)
print("4. row sums:", p.sum(axis=1).round(12), "| shape", p.shape)

# Exercise 5: strides of a 3-D float32 array and a slice of it
t = np.zeros((10, 20, 30), dtype=np.float32)
print("5. strides", t.strides, "| t[:, ::2, :] strides", t[:, ::2, :].strides)

# Exercise 7: roofline estimates
read_s = 1e9 * 4 / 50e9
matmul_s = 2 * 8192**3 / 160e9
print(
    f"7. sum of 1e9 float32 at 50 GB/s: {read_s * 1000:.0f} ms | 8192^3 matmul at 160 GFLOP/s: {matmul_s:.1f} s"
)
