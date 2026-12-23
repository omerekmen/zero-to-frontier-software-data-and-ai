# 2.3 NumPy and vectorization

[Contents](../README.md) · [Part II](README.md) · [← 2.2 Python for ML](02-python-for-ml.md) · [2.4 Tabular data tools →](04-tabular-data-tools.md) · [Code](code/)

Every numerical library in Python, from pandas to PyTorch, is built on the idea in this chapter: store numbers side by side in one block of memory and run each operation over the whole block in compiled code, instead of one Python step per number. NumPy is where that idea is easiest to see. The chapter teaches arrays and vectorized code at L2, broadcasting and memory layout at L3, and at L4 what actually limits the speed of numerical code, measured on the test machine.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | Arrays; Vectorization | Replace loops with array operations, index and filter arrays, and know when a slice shares memory |
| L3 | Broadcasting; Memory layout; Why Python loops are slow | Combine arrays of different shapes without copies, reason about strides and contiguity, and explain the speed gap in numbers |
| L4 | Performance limits; Rust | Tell memory-bound from compute-bound code, remove temporaries, and estimate the best possible speed of a kernel |

**Prerequisites.** Chapters [2.1](01-programming-from-zero.md) and [2.2](02-python-for-ml.md), and vectors and matrices from Part I 1.2. The L4 layers use floating-point formats from 1.12.

## [L2] Arrays

A NumPy array is three things: one block of memory, a *dtype* that says how to read each element (`float64` is 8 bytes, `float32` 4, `uint8` 1), and a *shape* that says how the elements are arranged, such as `(2, 3)` for two rows of three. Every element has the same type, which is what lets NumPy run a loop over the block in compiled code instead of asking Python about each element.

| Create | Gives |
| --- | --- |
| `np.array([[1.0, 2.0], [3.0, 4.0]])` | An array from nested lists |
| `np.zeros((2, 3))`, `np.ones(3)` | Filled with 0 or 1 |
| `np.arange(5)`, `np.linspace(0, 1, 5)` | A range by step; a range by count, ends included |
| `rng = np.random.default_rng(0)`, then `rng.normal(size=3)` | Reproducible random numbers from a seeded generator |

Indexing extends list indexing to several axes: `a[1, 2]` is row 1, column 2; `a[:, 1]` is the whole second column; `a[-1, ::-1]` is the last row reversed. Two more kinds of index select by condition and by list: `x[x > 0]` keeps the positive elements, and `x[[0, 2, 4]]` picks elements 0, 2 and 4.

### Views and copies

The most important rule in NumPy is which operations share memory with the original array:

| Operation | Result | Changing the result changes the original? |
| --- | --- | --- |
| Basic slice: `a[0]`, `a[:, 1]`, `a[::2]` | View | Yes |
| `reshape`, `.T`, `ravel()` when the layout allows | View | Yes |
| Boolean mask: `x[x > 0]` | Copy | No |
| List of indices: `x[[0, 2, 4]]` | Copy | No |
| Arithmetic: `a * 2`, `a + b` | New array | No |
| `a.copy()`, `np.array(a)` | Copy | No |

A view is cheap: no data moves, which is why slicing a large array costs nothing. It is also a trap, the 2.1 picture of two names for one list in a new form: a function that changes a slice it was given changes the caller's array. When in doubt, `np.shares_memory(a, b)` answers, and `.copy()` breaks the link. Assignment through a mask, as in `x[x < 0] = 0`, writes into the original, which is the idiomatic way to clip or clean values in place.

```python
"""Chapter 2.3: NumPy arrays, indexing, and which operations share memory."""

import numpy as np

# 1. An array: one block of memory, one dtype, a shape
a = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
print("1. a =", a.tolist())
print(
    "   shape",
    a.shape,
    "| ndim",
    a.ndim,
    "| dtype",
    a.dtype,
    "| itemsize",
    a.itemsize,
    "bytes | nbytes",
    a.nbytes,
)
print("   int array:", np.arange(5), "dtype", np.arange(5).dtype)
print(
    "   zeros",
    np.zeros(3),
    "| ones",
    np.ones((2, 2)).tolist(),
    "| linspace",
    np.linspace(0, 1, 5),
)
rng = np.random.default_rng(0)
print("   random normal:", rng.normal(size=3).round(4))

# 2. Indexing and slicing
print(
    "2. a[1, 2] =",
    a[1, 2],
    "| a[0] =",
    a[0],
    "| a[:, 1] =",
    a[:, 1],
    "| a[-1, ::-1] =",
    a[-1, ::-1],
)

# 3. A slice is a view: it shares memory with the original
row = a[0]
row[0] = 100.0
print(
    "3. after row[0] = 100:", a.tolist(), "| shares memory:", np.shares_memory(a, row)
)
a[0, 0] = 1.0

# 4. Boolean masks and fancy indexing make copies
x = np.array([3, -1, 4, -1, 5, -9, 2, 6])
mask = x > 0
print("4. mask:", mask.astype(int), "| x[mask] =", x[mask], "| count:", mask.sum())
picked = x[[0, 2, 4]]
picked[0] = 99
print(
    "   fancy-indexed copy changed, x unchanged:",
    x[:3],
    "| shares memory:",
    np.shares_memory(x, picked),
)
x[x < 0] = 0
print("   x[x < 0] = 0 writes in place:", x)

# 5. Reshape gives a new view of the same data when it can
b = np.arange(12)
m = b.reshape(3, 4)
print("5. b.reshape(3, 4):", m.tolist(), "| shares memory:", np.shares_memory(b, m))
print(
    "   m.T shape",
    m.T.shape,
    "| m.ravel() is a view:",
    np.shares_memory(m, m.ravel()),
    "| m.T.ravel() is a view:",
    np.shares_memory(m, m.T.ravel()),
)

# 6. dtype matters: integer overflow wraps, float32 rounds
pixels = np.array([250, 200], dtype=np.uint8)
print("6. uint8 pixels + 10 =", pixels + np.uint8(10), "(wrapped silently past 255)")
print("   as int64:", pixels.astype(np.int64) + 10)
print(
    "   float32(0.1) =",
    f"{np.float32(0.1):.10f}",
    "| float64(0.1) =",
    f"{np.float64(0.1):.10f}",
)
```

Output:

```text
1. a = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
   shape (2, 3) | ndim 2 | dtype float64 | itemsize 8 bytes | nbytes 48
   int array: [0 1 2 3 4] dtype int64
   zeros [0. 0. 0.] | ones [[1.0, 1.0], [1.0, 1.0]] | linspace [0.   0.25 0.5  0.75 1.  ]
   random normal: [ 0.1257 -0.1321  0.6404]
2. a[1, 2] = 6.0 | a[0] = [1. 2. 3.] | a[:, 1] = [2. 5.] | a[-1, ::-1] = [6. 5. 4.]
3. after row[0] = 100: [[100.0, 2.0, 3.0], [4.0, 5.0, 6.0]] | shares memory: True
4. mask: [1 0 1 0 1 0 1 1] | x[mask] = [3 4 5 2 6] | count: 5
   fancy-indexed copy changed, x unchanged: [ 3 -1  4] | shares memory: False
   x[x < 0] = 0 writes in place: [3 0 4 0 5 0 2 6]
5. b.reshape(3, 4): [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]] | shares memory: True
   m.T shape (4, 3) | m.ravel() is a view: True | m.T.ravel() is a view: False
6. uint8 pixels + 10 = [  4 210] (wrapped silently past 255)
   as int64: [260 210]
   float32(0.1) = 0.1000000015 | float64(0.1) = 0.1000000000
```

**Reading it.** Six floats take 48 bytes, exactly 8 each, with no per-object overhead; the same numbers as a Python list would be six 24-byte float objects plus pointers. Line 3 shows a view at work: writing into `row` changed `a`. `m.ravel()` returned a view because the rows of `m` already sit end to end in memory, but `m.T.ravel()` had to copy, because reading the transpose row by row means jumping around in memory; the Memory layout layer explains why. Line 6 holds two silent dangers. `uint8` arithmetic wraps around at 256, so 250 + 10 gives 4 with no warning, a classic bug when adjusting image pixels; convert to a wider type first. And `float32` keeps about 7 significant digits, so 0.1 is stored as 0.1000000015, the price of halving memory, which deep learning usually pays gladly (Part I 1.12).

## [L2] Vectorization

*Vectorized* code states an operation on a whole array and lets NumPy run the loop in compiled code. `a * 2` doubles every element, `a + b` adds two arrays element by element, and `np.exp(a)`, `np.sqrt(a)` and their many relatives, called *ufuncs*, apply a function to each element. *Reductions* collapse an axis: `m.sum()` adds everything, `m.sum(axis=0)` adds down each column and `m.sum(axis=1)` along each row. The axis named is the one that disappears.

The question is how much faster this is, and the honest answer depends on the size of the array and on the operation. `ch2_3_speed.py` computes the same sum of squares four ways, a Python `for` loop, a generator expression, `(a * a).sum()` and `np.dot(a, a)`, for arrays from 10 to 10 million elements:

![Per element, a Python loop costs 15 ns at any size; NumPy under 2.5 ns past 1,000. ch2_3_speed.csv, written by ch2_3_speed.py · the run printed below](images/03-1-per-element-a-python-loop-costs.png)

*ch2\_3\_speed.csv, written by ch2\_3\_speed.py · the run printed below*

```python
"""Chapter 2.3: the same sum of squares as a Python loop, a generator and NumPy."""

import csv
import timeit
from collections.abc import Callable

import numpy as np


def loop_sum(xs: list[float]) -> float:
    total = 0.0
    for x in xs:
        total += x * x
    return total


def gen_sum(xs: list[float]) -> float:
    return sum(x * x for x in xs)


def numpy_sum(a: np.ndarray) -> float:
    return float((a * a).sum())


def numpy_dot(a: np.ndarray) -> float:
    return float(np.dot(a, a))


def ns_per_element(
    func: Callable[[list[float]], float] | Callable[[np.ndarray], float],
    data: object,
    n: int,
) -> float:
    """Best of 5 repeats, each long enough to measure; nanoseconds per element."""
    timer = timeit.Timer(lambda: func(data))  # type: ignore[arg-type]
    number, _ = timer.autorange()
    return min(timer.repeat(repeat=5, number=number)) / number / n * 1e9


rng = np.random.default_rng(0)
rows = []
print(
    f"{'n':>12} {'loop':>9} {'generator':>10} {'numpy':>8} {'np.dot':>8}   ns per element"
)
for n in [10, 100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000]:
    a = rng.random(n)
    xs = a.tolist()
    assert abs(loop_sum(xs) - numpy_sum(a)) <= 1e-9 * numpy_sum(a)
    per = {
        "loop": ns_per_element(loop_sum, xs, n),
        "generator": ns_per_element(gen_sum, xs, n),
        "numpy": ns_per_element(numpy_sum, a, n),
        "np.dot": ns_per_element(numpy_dot, a, n),
    }
    print(
        f"{n:>12,} {per['loop']:>9.2f} {per['generator']:>10.2f}"
        f" {per['numpy']:>8.2f} {per['np.dot']:>8.2f}"
    )
    rows += [(method, n, ns) for method, ns in per.items()]

names = {
    "loop": "Python loop",
    "generator": "generator",
    "numpy": "(a * a).sum()",
    "np.dot": "np.dot(a, a)",
}
with open("ch2_3_speed.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["method", "n", "ns_per_element"])
    writer.writerows((names[m], n, f"{ns:.3f}") for m, n, ns in rows)
```

Output:

```text
           n      loop  generator    numpy   np.dot   ns per element
          10     19.73      34.09    64.04    40.05
         100     14.87      19.52     6.46     4.33
       1,000     14.30      18.04     1.06     0.51
      10,000     14.32      17.73     0.40     0.12
     100,000     14.68      18.26     0.63     0.06
   1,000,000     16.50      19.21     1.23     0.13
  10,000,000     15.91      18.44     2.22     0.15
```

**Reading it.** Four facts hold across all four runs of the script. The Python loop costs 14 to 22 ns per element from 1,000 elements up, whatever the size; the cost is per step, so a loop simply scales with the data. NumPy has a fixed cost of 0.4 to 0.65 µs per call, which is why it loses below about 100 elements; vectorizing pays when each call does a lot of work. Between 10,000 and 100,000 elements `(a * a).sum()` costs 0.40 to 0.63 ns per element, about 30 times faster than the loop, and `np.dot` 0.06 to 0.19 ns, more than 100 times faster. Past a million elements `(a * a).sum()` slows to 0.9 to 2.7 ns, because it first builds the temporary array `a * a`, 8 or 80 MB here, which no longer fits in the processor's cache and must round-trip through main memory; `np.dot` builds no temporary and stays at 0.13 to 0.22 ns. The L4 layer measures this limit directly.

The same rewrite applies to real training code. `ch2_3_vectorize.py` takes one gradient step of 2.1's temperature model on a million examples, once with a Python loop and once with arrays, where the whole step is two lines: `err = w * x + b - f`, then the updates `w - lr * 2 * (err @ x) / n` and `b - lr * 2 * err.mean()`. Both give w = 6.237926 and b = 10.003440 after the step, the loop in 0.063 to 0.122 s and the arrays in 6.8 to 9.2 ms over four runs, and 100 vectorized steps recover F = 1.8000 × C + 32.0000 in under half a second.

```python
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
```

Output:

```text
1. m * 10 = [[10.0, 20.0, 30.0], [40.0, 50.0, 60.0]] | np.sqrt(m)[0] = [1.    1.414 1.732]
   sum all: 21.0 | axis=0 (down columns): [5. 7. 9.] | axis=1 (along rows): [ 6. 15.]
   mean per column: [2.5 3.5 4.5] | argmax per row: [2 2]
2. one step on 1,000,000 examples: loop 0.063 s, numpy 7.0 ms
   same result: w 6.237926 vs 6.237926, b 10.003440 vs 10.003440
3. 100 full-batch steps in 0.29 s: MSE 1.44e-16
   in Celsius units: F = 1.8000 * C + 32.0000
```

## [L3] Broadcasting

Arithmetic on two arrays of different shapes works whenever the shapes are *compatible*. NumPy lines the shapes up from the right and, wherever one array has size 1 along an axis, reuses that one slice as often as the other array needs. No data is copied: the stretched axis gets a *stride* of 0, which means “stay on the same element”, as the output below shows for `np.broadcast_to`.

![Broadcasting stretches size-1 axes without copying: (4, 1) + (3,) gives (4, 3). The first example of ch2_3_broadcasting.py](images/03-2-broadcasting-stretches-size-1-axes-without.png)

*The first example of ch2\_3\_broadcasting.py*

Broadcasting is how most array code avoids loops. `None` (also written `np.newaxis`) inserts a size-1 axis where you need one, and `keepdims=True` keeps a reduced axis as size 1 so the result lines up again.

| Task | Shapes | Code |
| --- | --- | --- |
| Centre each column | (n, d) and (d,) | `X - X.mean(axis=0)` |
| Scale each row to length 1 | (n, d) and (n, 1) | `X / np.linalg.norm(X, axis=1, keepdims=True)` |
| Add a bias to a batch of activations | (batch, units) and (units,) | `H @ W + b`, in every neural network layer |
| Outer product or lookup table | (m, 1) and (1, n) | `a[:, None] * b[None, :]` |
| All pairwise differences | (n, 1, d) and (1, m, d) | `P[:, None, :] - Q[None, :, :]` |

The same power makes a classic silent bug. If predictions have shape `(n, 1)` and targets shape `(n,)`, then `pred - y` broadcasts to an `(n, n)` matrix of every prediction minus every target, and `((pred - y) ** 2).mean()` returns a number that looks like a loss but is wrong, with no error. Check shapes, or flatten with `pred.ravel()`, wherever a model's output meets its labels.

The script computes all squared distances between 500 points and 400 points in 64 dimensions, a step inside nearest-neighbour search and clustering, four ways:

```python
"""Chapter 2.3: broadcasting rules, and pairwise distances four ways."""

import time

import numpy as np
from scipy.spatial.distance import cdist

# 1. The rules in action
a = np.array([[0], [10], [20], [30]])  # shape (4, 1)
b = np.array([0, 1, 2])  # shape (3,)
print("1. (4, 1) + (3,) ->", (a + b).shape)
print((a + b).tolist())
try:
    np.ones((2, 3)) + np.ones(2)
except ValueError as err:
    print("   (2, 3) + (2,):", err)
print(
    "   broadcast_to((3,), (4, 3)) strides:",
    np.broadcast_to(b, (4, 3)).strides,
    "| bytes copied: 0",
)

# 2. Centre and scale each column of a data matrix
rng = np.random.default_rng(0)
X = rng.normal(loc=[0.0, 50.0, -3.0], scale=[1.0, 10.0, 0.1], size=(1000, 3))
Z = (X - X.mean(axis=0)) / X.std(axis=0)  # (1000, 3) op (3,)
print(
    "2. column means after:",
    Z.mean(axis=0).round(12) + 0.0,
    "| stds:",
    Z.std(axis=0).round(12),
)
row_norms = np.linalg.norm(X, axis=1, keepdims=True)  # (1000, 1), ready to broadcast
print(
    "   keepdims shape:",
    row_norms.shape,
    "| unit rows:",
    np.allclose(np.linalg.norm(X / row_norms, axis=1), 1.0),
)

# 3. All pairwise squared distances between two point sets
P = rng.normal(size=(500, 64))
Q = rng.normal(size=(400, 64))


def by_loops(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    out = np.empty((len(p), len(q)))
    for i in range(len(p)):
        for j in range(len(q)):
            out[i, j] = ((p[i] - q[j]) ** 2).sum()
    return out


def by_broadcast(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    # (500, 1, 64) - (1, 400, 64) -> (500, 400, 64)
    diff = p[:, None, :] - q[None, :, :]
    return (diff**2).sum(axis=2)


def by_matmul(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    # |p - q|^2 = |p|^2 + |q|^2 - 2 p.q, using one matrix product
    sq_p = (p**2).sum(axis=1)[:, None]
    sq_q = (q**2).sum(axis=1)[None, :]
    return np.maximum(sq_p + sq_q - 2 * p @ q.T, 0.0)


def by_scipy(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    return cdist(p, q, "sqeuclidean")


reference = by_scipy(P, Q)
print("3. 500 x 400 distances in 64 dimensions:")

for name, fn in [
    ("loops", by_loops),
    ("broadcast", by_broadcast),
    ("matmul", by_matmul),
    ("cdist", by_scipy),
]:
    best = float("inf")
    for _ in range(1 if name == "loops" else 5):
        start = time.perf_counter()
        D = fn(P, Q)
        best = min(best, time.perf_counter() - start)
    max_err = np.abs(D - reference).max()
    print(f"   {name:<9} {best * 1000:8.1f} ms   max error vs scipy {max_err:.1e}")
print(
    f"   the broadcast version builds a temporary of {500 * 400 * 64 * 8 / 2**20:.0f} MiB"
)
```

Output:

```text
1. (4, 1) + (3,) -> (4, 3)
[[0, 1, 2], [10, 11, 12], [20, 21, 22], [30, 31, 32]]
   (2, 3) + (2,): operands could not be broadcast together with shapes (2,3) (2,) 
   broadcast_to((3,), (4, 3)) strides: (0, 8) | bytes copied: 0
2. column means after: [0. 0. 0.] | stds: [1. 1. 1.]
   keepdims shape: (1000, 1) | unit rows: True
3. 500 x 400 distances in 64 dimensions:
   loops        226.3 ms   max error vs scipy 2.0e-13
   broadcast     62.1 ms   max error vs scipy 2.0e-13
   matmul         1.2 ms   max error vs scipy 2.0e-13
   cdist          3.5 ms   max error vs scipy 0.0e+00
   the broadcast version builds a temporary of 98 MiB
```

**Reading it.** Over four runs the double loop took 216 to 244 ms, broadcasting 59 to 68 ms, SciPy's `cdist` 3.4 to 3.6 ms and the matrix-product version 0.9 to 1.2 ms. Broadcasting removed the Python loop but paid for it in memory: it builds the full 500 × 400 × 64 array of differences, 98 MiB, only to sum it away, so it is limited by memory traffic, and at 5,000 points per side the same line would need 11.9 GiB. The matrix-product version rewrites the distance algebraically so that the heavy work is a single `p @ q.T`, which NumPy hands to an optimized BLAS library that keeps the processor's vector units busy, and can also spread the work over several cores, as it did here on both cores of the test machine; the L4 layer compares one core with two. The rewrite has a price, visible in the error column: subtracting `2 p·q` from `|p|² + |q|²` cancels digits when two points are close (Part I 1.12), which is why the code clamps results at zero and why its error, 2 × 10⁻¹³, is not zero. For distances this is usually fine; for points that are nearly identical, compute the differences directly.

## [L3] Memory layout

Memory is one long row of bytes, so every array, whatever its shape, is stored as one flat block. Two pieces of metadata turn the block into a table. The shape says how many elements lie along each axis, and the *strides* say how many bytes to step to reach the next element along each axis. A 3 × 4 array of float64 stored row by row has strides `(32, 8)`: one step along a row moves 8 bytes, one step down a column moves a whole row of 32 bytes.

![A transpose moves no data: it walks the same memory with swapped strides. Section 1 of ch2_3_layout.py, drawn](images/03-3-a-transpose-moves-no-data-it.png)

*Section 1 of ch2\_3\_layout.py, drawn*

Row-by-row storage is called *C order*, and it is NumPy's default; column-by-column storage, the default of Fortran, MATLAB and R, is *F order*, with strides `(8, 24)` for the same array. Many operations simply change the strides and keep the data. A transpose swaps them. A slice with a step multiplies them, so `m[:, ::2]` has strides `(32, 16)` and skips every other element. An array is *contiguous* when walking it in its own order visits the block from start to end without gaps.

The layout matters because of how processors read memory. Memory arrives in 64-byte *cache lines*, eight float64 values at a time, and the processor prefetches the next lines when it sees a sequential walk. Reading along a row uses every value in each line; reading down a column of a large C-order array uses one value per line and defeats the prefetcher. The test machine has 48 KiB of first-level cache and 2 MiB of second-level cache per core, so a 128 MB array lives in main memory and the walking order shows.

```python
"""Chapter 2.3: strides, contiguity, and why the direction of a loop matters."""

import time
from collections.abc import Callable

import numpy as np


def best_ms(work: Callable[[], object], repeats: int = 5) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best * 1000


# 1. Strides: how many bytes to step for one move along each axis
m = np.arange(12, dtype=np.float64).reshape(3, 4)
print(
    "1. m.shape", m.shape, "strides", m.strides, "| C-contiguous", m.flags.c_contiguous
)
print(
    "   m.T.shape",
    m.T.shape,
    "strides",
    m.T.strides,
    "| same memory:",
    np.shares_memory(m, m.T),
)
f = np.asfortranarray(m)
print("   Fortran order strides", f.strides, "| F-contiguous", f.flags.f_contiguous)
print(
    "   m[:, ::2] strides",
    m[:, ::2].strides,
    "| contiguous:",
    m[:, ::2].flags.c_contiguous,
)
print("   memory order of m:  ", m.ravel(order="K").astype(int).tolist())
print("   memory order of m.T:", m.T.ravel(order="K").astype(int).tolist())

# 2. Same arithmetic, different memory order
n = 4000
a = np.random.default_rng(0).random((n, n))  # 128 MB, C order
print(f"2. {n} x {n} float64 array, {a.nbytes / 1e6:.0f} MB")
t_rows = best_ms(lambda: [a[i, :].sum() for i in range(n)])
t_cols = best_ms(lambda: [a[:, j].sum() for j in range(n)])
print(f"   sum each row (contiguous):          {t_rows:7.1f} ms")
print(f"   sum each column (stride {a.strides[0]} bytes): {t_cols:7.1f} ms")
print(
    f"   a.sum(axis=1): {best_ms(lambda: a.sum(axis=1)):5.1f} ms | a.sum(axis=0): {best_ms(lambda: a.sum(axis=0)):5.1f} ms"
)

# 3. A transpose is free; making it contiguous is a real copy
print(
    f"3. a.T: {best_ms(lambda: a.T) * 1000:.1f} us | np.ascontiguousarray(a.T): {best_ms(lambda: np.ascontiguousarray(a.T)):.0f} ms | a.copy(): {best_ms(lambda: a.copy()):.0f} ms"
)
```

Output:

```text
1. m.shape (3, 4) strides (32, 8) | C-contiguous True
   m.T.shape (4, 3) strides (8, 32) | same memory: True
   Fortran order strides (8, 24) | F-contiguous True
   m[:, ::2] strides (32, 16) | contiguous: False
   memory order of m:   [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
   memory order of m.T: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
2. 4000 x 4000 float64 array, 128 MB
   sum each row (contiguous):             15.8 ms
   sum each column (stride 32000 bytes):    60.1 ms
   a.sum(axis=1):  12.6 ms | a.sum(axis=0):  11.3 ms
3. a.T: 0.1 us | np.ascontiguousarray(a.T): 71 ms | a.copy(): 35 ms
```

**Reading it.** The two “memory order” lines are identical: `m.T` is the same twelve numbers in the same place, read with different strides. Summing the 4,000 rows one by one took 11.8 to 15.8 ms over four runs, and summing the 4,000 columns one by one took 39.1 to 60.1 ms, three to four times longer in each run for the same additions, because each column steps 32,000 bytes between elements. NumPy's own `a.sum(axis=0)` is not slow, 4.9 to 11.3 ms against 8.3 to 12.6 ms for `axis=1`: rather than walking down each column, it adds whole rows together, which reads memory in order. The lesson generalizes beyond NumPy: arrange loops so the innermost one walks the last axis of a C-order array.

Line 3 is the cost of fixing a bad layout. The transpose itself took 0.1 to 0.2 µs, since it only builds new metadata, but making it contiguous with `np.ascontiguousarray` took 63 to 83 ms, about twice as long as an ordinary copy (30 to 35 ms) because the reads jump around memory. Libraries that need contiguous input, such as PyTorch's `.view()` or the C and Rust code of 2.10, force exactly this copy, so it is worth knowing when your arrays are already in order. `arr.flags` shows contiguity, and `np.ascontiguousarray` returns the array unchanged when it is already contiguous.

## [L3] Why Python loops are slow

The 15 ns per element of the Vectorization layer is about 35 processor cycles to multiply one number by itself and add it to a total, work that takes the hardware a fraction of a cycle. The script below shows where the cycles go.

```python
"""Chapter 2.3: what one step of a Python loop costs, against NumPy's inner loop."""

import dis
import sys
import timeit

import numpy as np


def sum_squares(xs: list[float]) -> float:
    total = 0.0
    for x in xs:
        total += x * x
    return total


def empty_loop(xs: list[float]) -> None:
    for _ in xs:
        pass


# 1. The bytecode the interpreter runs for every element
loop_ops = []
inside = False
for ins in dis.get_instructions(sum_squares):
    if ins.opname == "FOR_ITER":
        inside = True
    if inside:
        loop_ops.append(ins.opname)
    if ins.opname == "JUMP_BACKWARD":
        break
print(f"1. bytecode per element ({len(loop_ops)} instructions):", " ".join(loop_ops))

# 2. Measured cost per element
n = 1_000_000
a = np.random.default_rng(0).random(n)
xs = a.tolist()


def per_element_ns(stmt: str) -> float:
    timer = timeit.Timer(stmt, globals=globals())
    return min(timer.repeat(repeat=5, number=5)) / 5 / n * 1e9


t_empty = per_element_ns("empty_loop(xs)")
t_loop = per_element_ns("sum_squares(xs)")
t_dot = per_element_ns("np.dot(a, a)")
ghz = 2.3
print(
    f"2. empty loop      {t_empty:5.2f} ns per element = {t_empty * ghz:5.1f} cycles at {ghz} GHz"
)
print(f"   sum of squares  {t_loop:5.2f} ns per element = {t_loop * ghz:5.1f} cycles")
print(f"   np.dot          {t_dot:5.2f} ns per element = {t_dot * ghz:5.2f} cycles")

# 3. Memory per element
print(
    f"3. list: 8-byte pointer + {sys.getsizeof(1.5)}-byte float object = {8 + sys.getsizeof(1.5)} bytes per number"
)
print(
    f"   array: {a.itemsize} bytes per number, side by side ({a.nbytes / 1e6:.0f} MB for {n:,})"
)
```

Output on Python 3.15; other versions print slightly different instruction names:

```text
1. bytecode per element (8 instructions): FOR_ITER STORE_FAST LOAD_FAST_BORROW_LOAD_FAST_BORROW LOAD_FAST_BORROW BINARY_OP BINARY_OP STORE_FAST JUMP_BACKWARD
2. empty loop       4.14 ns per element =   9.5 cycles at 2.3 GHz
   sum of squares  15.14 ns per element =  34.8 cycles
   np.dot           0.35 ns per element =  0.81 cycles
3. list: 8-byte pointer + 24-byte float object = 32 bytes per number
   array: 8 bytes per number, side by side (8 MB for 1,000,000)
```

**Reading it.** Each element of the loop costs four kinds of work, none of which is the arithmetic.

1. **Interpreting.** The body compiles to eight bytecode instructions, and the interpreter fetches, decodes and dispatches every one of them for every element. Even an empty loop costs about 4 ns, about 10 cycles at the nominal 2.3 GHz: 4.1 to 4.9 ns in three of four runs, and 8.8 ns in one slow run. Since Python 3.11 the interpreter *specializes* instructions it sees repeatedly, so `BINARY_OP` learns that it is multiplying floats, but it still checks that guess on every pass.
2. **Boxing.** `x * x` does not produce 8 bytes in a register; it allocates a new 24-byte float object on the heap, and `total += ...` allocates another. Every element creates and frees two objects and updates reference counts.
3. **Indirection.** A list holds 8-byte pointers to float objects that live wherever the allocator put them, 32 bytes per number in all, so walking the list jumps around memory instead of streaming through it.
4. **No vector instructions.** The processor can multiply and add four float64 values in one AVX2 instruction, or eight with the AVX-512 instructions the test machine also has, but the interpreter handles one object at a time.

NumPy's `np.dot` avoids all four: one compiled loop over a contiguous block of raw doubles, using vector instructions and, for a vector this long, both cores, at under one cycle per element here. The ways to escape the interpreter in a hot loop are the subjects of later chapters: vectorize with NumPy or PyTorch, compile a function with a tool such as Numba, or write the loop in Rust and call it from Python (2.7 to 2.10). CPython itself is also gaining a just-in-time compiler, still experimental and off by default ([PEP 744](https://peps.python.org/pep-0744/)).

## [L4] Performance limits

Once the interpreter is out of the way, numerical code runs into one of two hardware limits: how fast memory can deliver bytes, its *bandwidth*, or how fast the cores can do arithmetic, their peak FLOP/s. Which limit applies depends on the kernel's *arithmetic intensity*, the floating-point operations it performs per byte it moves. Summing an array does 1 addition per 8-byte number, an intensity of 0.125, so it finishes the arithmetic long before the next bytes arrive. Multiplying two n × n matrices does 2n³ operations on 3n² numbers, an intensity of n/12, so large products keep the arithmetic units busy. The *roofline model* draws both limits on one chart: speed can rise with intensity along the memory roof until it meets the compute roof.

![Memory speed caps array arithmetic below 5 GFLOP/s; matmul reaches 79. ch2_3_roofline.csv, written by ch2_3_limits.py · the run printed below, one BLAS thread](images/03-4-memory-speed-caps-array-arithmetic-below.png)

*ch2\_3\_roofline.csv, written by ch2\_3\_limits.py · the run printed below, one BLAS thread*

One fact about threads matters here. NumPy's BLAS library, OpenBLAS in the wheels on PyPI, uses every core by default, two on the test machine, for matrix products and for long dot products; the earlier layers of this chapter ran with that default. The script uses `threadpoolctl`, a package that ships with scikit-learn, to set the thread count explicitly for each measurement; the environment variable `OPENBLAS_NUM_THREADS` does the same for a whole process.

```python
"""Chapter 2.3: what limits numerical code: memory bandwidth or arithmetic."""

import csv
import time
from collections.abc import Callable

import numpy as np
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]


def best_s(work: Callable[[], object], repeats: int = 7) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best


rng = np.random.default_rng(0)
n = 25_000_000  # 200 MB of float64: far larger than any cache
x = rng.random(n)
y = np.empty_like(x)

# 1. Memory bandwidth: bytes moved per second
t_sum = best_s(lambda: x.sum())
# np.dot would otherwise use every core, so pin it to one like x.sum()
with threadpool_limits(limits=1, user_api="blas"):
    t_dot = best_s(lambda: np.dot(x, x))
t_copy = best_s(lambda: np.copyto(y, x))
read_gbs = x.nbytes / min(t_sum, t_dot) / 1e9  # the faster of two pure reads
print(
    f"1. read 200 MB with x.sum():      {t_sum * 1000:6.1f} ms = {x.nbytes / t_sum / 1e9:5.1f} GB/s"
)
print(
    f"   read 200 MB with np.dot(x, x): {t_dot * 1000:6.1f} ms = {x.nbytes / t_dot / 1e9:5.1f} GB/s"
)
print(
    f"   copy 200 MB (read + write):    {t_copy * 1000:6.1f} ms = {2 * x.nbytes / t_copy / 1e9:5.1f} GB/s"
)

# 2. Temporaries: the same y = 2x + 1, two ways
t_naive = best_s(lambda: 2.0 * x + 1.0)


def in_place() -> None:
    np.multiply(x, 2.0, out=y)
    np.add(y, 1.0, out=y)


t_inplace = best_s(in_place)
print(f"2. 2.0 * x + 1.0 (one temporary): {t_naive * 1000:6.1f} ms")
print(f"   multiply and add with out=y:   {t_inplace * 1000:6.1f} ms")

# 3. Compute: matrix multiplication on one and two cores, float64 and float32
points = [
    ("x.sum()", 1 / 8, n / t_sum / 1e9),
    ("np.dot(x, x)", 2 / 8, 2 * n / t_dot / 1e9),
    ("2.0 * x + 1.0", 2 / 32, 2 * n / t_naive / 1e9),
]


def matmul_seconds(a: np.ndarray, b: np.ndarray) -> float:
    return best_s(lambda: a @ b)


print("3. matrix multiply A @ B, n x n:")
for size in [128, 512, 2000]:
    a = rng.random((size, size))
    b = rng.random((size, size))
    flops = 2 * size**3
    for threads in [1, 2]:
        with threadpool_limits(limits=threads, user_api="blas"):
            t = matmul_seconds(a, b)
        print(
            f"   n = {size:>4}, float64, {threads} thread(s): {t * 1000:7.2f} ms = {flops / t / 1e9:6.1f} GFLOP/s"
        )
        if threads == 1:
            points.append((f"matmul n={size}", size / 12, flops / t / 1e9))
a32, b32 = a.astype(np.float32), b.astype(np.float32)
with threadpool_limits(limits=1, user_api="blas"):
    t32 = matmul_seconds(a32, b32)
print(
    f"   n = 2000, float32, 1 thread(s): {t32 * 1000:7.2f} ms = {2 * 2000**3 / t32 / 1e9:6.1f} GFLOP/s"
)

# 4. The roofline: performance against arithmetic intensity (one core)
peak = max(p[2] for p in points)
print(
    f"4. one-core roof: {read_gbs:.1f} GB/s x intensity, capped at {peak:.1f} GFLOP/s"
)
for name, intensity, gflops in points:
    bound = min(peak, read_gbs * intensity)
    print(
        f"   {name:<15} {intensity:7.3f} flop/byte  {gflops:6.2f} GFLOP/s  ({gflops / bound:4.0%} of roof)"
    )

with open("ch2_3_roofline.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["kernel", "intensity", "gflops", "bandwidth_gbs", "peak_gflops"])
    for name, intensity, gflops in points:
        writer.writerow(
            [
                name,
                f"{intensity:.4f}",
                f"{gflops:.3f}",
                f"{read_gbs:.2f}",
                f"{peak:.2f}",
            ]
        )
```

Output:

```text
1. read 200 MB with x.sum():        10.6 ms =  18.8 GB/s
   read 200 MB with np.dot(x, x):   11.5 ms =  17.5 GB/s
   copy 200 MB (read + write):      30.1 ms =  13.3 GB/s
2. 2.0 * x + 1.0 (one temporary):   85.3 ms
   multiply and add with out=y:     38.9 ms
3. matrix multiply A @ B, n x n:
   n =  128, float64, 1 thread(s):    0.08 ms =   55.7 GFLOP/s
   n =  128, float64, 2 thread(s):    0.05 ms =   80.3 GFLOP/s
   n =  512, float64, 1 thread(s):    3.94 ms =   68.2 GFLOP/s
   n =  512, float64, 2 thread(s):    2.00 ms =  134.1 GFLOP/s
   n = 2000, float64, 1 thread(s):  202.07 ms =   79.2 GFLOP/s
   n = 2000, float64, 2 thread(s):  102.75 ms =  155.7 GFLOP/s
   n = 2000, float32, 1 thread(s):   95.45 ms =  167.6 GFLOP/s
4. one-core roof: 18.8 GB/s x intensity, capped at 79.2 GFLOP/s
   x.sum()           0.125 flop/byte    2.35 GFLOP/s  (100% of roof)
   np.dot(x, x)      0.250 flop/byte    4.36 GFLOP/s  ( 93% of roof)
   2.0 * x + 1.0     0.062 flop/byte    0.59 GFLOP/s  ( 50% of roof)
   matmul n=128     10.667 flop/byte   55.67 GFLOP/s  ( 70% of roof)
   matmul n=512     42.667 flop/byte   68.22 GFLOP/s  ( 86% of roof)
   matmul n=2000   166.667 flop/byte   79.18 GFLOP/s  (100% of roof)
```

**Reading it.** The two kinds of kernel differ by a factor of more than 20 in speed, and the chart shows why: the element-wise kernels sit on the sloped memory roof and the matrix products on the flat compute roof. Nothing about the element-wise code can be tuned to go faster than the memory delivers; the only way up is to move fewer bytes per operation.

The shared cloud machine's memory speed varied from run to run: over four runs the faster read reached 12.5 to 18.8 GB/s. The relationships held in every run, which is why the chart plots one run's roof and its own points. Four practical lessons follow.

- **Temporaries cost bandwidth.** `2.0 * x + 1.0` writes the intermediate `2.0 * x` to memory and reads it back. Writing into a preallocated array with `out=` avoids the extra allocation and was faster in all four runs, 38 to 55 ms against 85 to 112 ms. Fusing operations so data passes through memory once is the main job of compilers such as `torch.compile` in 2.6.
- **Matrix products need size to reach the roof.** At n = 128 the product reached 56 to 57 GFLOP/s on one core and a second thread added only 10 to 44% (62 to 80); at n = 2000 it reached 78 to 79 GFLOP/s, and two threads doubled it, 153 to 156. Small matrices spend proportionally more time on setup and memory.
- **Halving the precision doubles the speed.** float32 ran the n = 2000 product at 166 to 170 GFLOP/s on one core, about twice float64, because each vector instruction holds twice as many numbers. This is the main reason deep learning trains in 32-bit and lower precisions (Part I 1.12).
- **Reformulate toward high intensity.** The pairwise distances of the Broadcasting layer went from about 60 ms to about 1 ms by recasting a memory-bound computation as a matrix product. The same move, turning many small operations into a few large matrix products, is behind batching in neural networks and the design of GPUs.

## [L4] Rust

The layout effects of this chapter belong to the hardware, not to Python, and a compiled language shows them with nothing in the way. The crate `strided` rebuilds NumPy's idea in about 100 lines: a `View` is a borrowed flat slice plus a shape and strides, and transposing it swaps the strides without touching the data. Rust is introduced properly in 2.7; here it is enough to read the loops. Strides are counted in elements, not bytes, so NumPy's `(32, 8)` appears as `(4, 1)`.

`Cargo.toml`:

```toml
[package]
name = "strided"
version = "0.1.0"
edition = "2024"

[dependencies]

[profile.release]
debug = false
```

`src/lib.rs`, without its tests:

```rust
//! Chapter 2.3: a strided view over a flat buffer, the way NumPy stores arrays.

/// A 2-D view: a flat slice plus a shape and strides counted in elements.
#[derive(Clone, Copy, Debug)]
pub struct View<'a> {
    data: &'a [f64],
    shape: (usize, usize),
    strides: (usize, usize),
}

impl<'a> View<'a> {
    /// A row-major (C-order) view of `data` with `rows` rows.
    pub fn row_major(data: &'a [f64], rows: usize, cols: usize) -> Self {
        assert_eq!(data.len(), rows * cols, "buffer does not match the shape");
        View {
            data,
            shape: (rows, cols),
            strides: (cols, 1),
        }
    }

    pub fn shape(&self) -> (usize, usize) {
        self.shape
    }

    pub fn strides(&self) -> (usize, usize) {
        self.strides
    }

    pub fn get(&self, i: usize, j: usize) -> f64 {
        assert!(i < self.shape.0 && j < self.shape.1, "index out of bounds");
        self.data[i * self.strides.0 + j * self.strides.1]
    }

    /// The transpose: swap shape and strides; no data is copied.
    pub fn t(&self) -> View<'a> {
        View {
            data: self.data,
            shape: (self.shape.1, self.shape.0),
            strides: (self.strides.1, self.strides.0),
        }
    }

    /// True when walking rows then columns visits the buffer in order.
    pub fn is_contiguous(&self) -> bool {
        self.strides == (self.shape.1, 1)
    }

    /// Copy into a new row-major buffer, like np.ascontiguousarray.
    pub fn to_contiguous(&self) -> Vec<f64> {
        let (rows, cols) = self.shape;
        let mut out = Vec::with_capacity(rows * cols);
        for i in 0..rows {
            for j in 0..cols {
                out.push(self.get(i, j));
            }
        }
        out
    }
}

/// Sum every element, row by row: the inner loop follows the last axis.
pub fn sum_row_order(v: &View) -> f64 {
    let (rows, cols) = v.shape();
    let mut total = 0.0;
    for i in 0..rows {
        for j in 0..cols {
            total += v.get(i, j);
        }
    }
    total
}

/// Sum every element, column by column: the inner loop jumps a whole row.
pub fn sum_col_order(v: &View) -> f64 {
    let (rows, cols) = v.shape();
    let mut total = 0.0;
    for j in 0..cols {
        for i in 0..rows {
            total += v.get(i, j);
        }
    }
    total
}

/// Sum of squares with one running total. Float addition is not associative,
/// so the compiler must keep this order: each addition waits for the last.
pub fn sum_squares(xs: &[f64]) -> f64 {
    xs.iter().map(|x| x * x).sum()
}

/// The same sum with eight independent totals, combined at the end. The
/// result can differ in the last bits, and the compiler can now use SIMD.
pub fn sum_squares_lanes(xs: &[f64]) -> f64 {
    let mut acc = [0.0f64; 8];
    let (chunks, tail) = xs.as_chunks::<8>(); // [f64; 8] blocks, then the leftover elements
    for c in chunks {
        for k in 0..8 {
            acc[k] += c[k] * c[k];
        }
    }
    acc.iter().sum::<f64>() + tail.iter().map(|x| x * x).sum::<f64>()
}
```

The five tests (`cargo test --release`, all passing) check that:

- the strides of a 3 × 4 view are `(4, 1)`, and its transpose has shape `(4, 3)` and strides `(1, 4)`;
- every element of the transpose equals the matching element of the original, and only the original is contiguous;
- the contiguous copy of the transpose is `[0, 4, 8, 1, 5, 9, 2, 6, 10, 3, 7, 11]`;
- both summation orders give the same total, and the one-total and eight-total sums of squares agree to 10⁻¹² relative;
- an index past the edge panics with `index out of bounds`.

`src/main.rs` times the same experiments as the Python layers:

```rust
use std::hint::black_box;
use std::time::Instant;

use strided::{View, sum_col_order, sum_row_order, sum_squares, sum_squares_lanes};

fn best_ms(mut work: impl FnMut() -> f64, repeats: usize) -> (f64, f64) {
    let mut best = f64::INFINITY;
    let mut result = 0.0;
    for _ in 0..repeats {
        let start = Instant::now();
        result = black_box(work());
        best = best.min(start.elapsed().as_secs_f64() * 1e3);
    }
    (best, result)
}

fn main() {
    let n = 4000;
    let data: Vec<f64> = (0..n * n)
        .map(|k| ((k * 7919) % 1000) as f64 / 1000.0)
        .collect();
    let v = View::row_major(&data, n, n);
    println!(
        "{n} x {n} f64 matrix, {} MB, strides {:?} (elements)",
        n * n * 8 / 1_000_000,
        v.strides()
    );

    let (t_row, s_row) = best_ms(|| sum_row_order(&v), 5);
    let (t_col, s_col) = best_ms(|| sum_col_order(&v), 5);
    println!("sum, row order:    {t_row:7.1} ms  (total {s_row:.1})");
    println!(
        "sum, column order: {t_col:7.1} ms  (total {s_col:.1}), {:.1}x slower",
        t_col / t_row
    );

    let (t_copy, _) = best_ms(|| v.t().to_contiguous()[0], 5);
    println!("contiguous copy of the transpose: {t_copy:.1} ms");

    let xs: Vec<f64> = data[..10_000_000].to_vec();
    let (t_sq, s_sq) = best_ms(|| sum_squares(&xs), 5);
    let (t_lanes, s_lanes) = best_ms(|| sum_squares_lanes(&xs), 5);
    println!(
        "sum of squares, one total:     {t_sq:.2} ms = {:.2} ns per element (total {s_sq:.1})",
        t_sq * 1e6 / 1e7
    );
    println!(
        "sum of squares, eight totals:  {t_lanes:.2} ms = {:.2} ns per element (total {s_lanes:.1})",
        t_lanes * 1e6 / 1e7
    );
}
```

Output of `cargo run --release`:

```text
4000 x 4000 f64 matrix, 128 MB, strides (4000, 1) (elements)
sum, row order:       24.5 ms  (total 7992000.0)
sum, column order:   143.0 ms  (total 7992000.0), 5.8x slower
contiguous copy of the transpose: 152.4 ms
sum of squares, one total:     12.14 ms = 1.21 ns per element (total 3328335.0)
sum of squares, eight totals:  7.73 ms = 0.77 ns per element (total 3328335.0)
```

Over four runs: row order 20.3 to 24.5 ms, column order 129.9 to 143.0 ms, the transposed copy 137.1 to 152.4 ms, one total 1.11 to 1.37 ns per element and eight totals 0.62 to 0.77 ns.

**Reading it.** With no interpreter at all, walking the matrix in the wrong order cost 5.8 to 6.8 times more than walking it in memory order, a bigger gap than NumPy's three to four times, because the compiled loop is fast enough that memory is the only thing left to wait for. The transposed copy is the same lesson: the naive double loop took 137 to 152 ms against NumPy's 63 to 83 ms, a reminder that a library's copy routine can walk memory more cleverly than a naive double loop; Exercise 6 asks how. The last two lines show something the Python layers hid. A single running total cannot use vector instructions, because floating-point addition is not associative and the compiler must not reorder it; each addition waits for the previous one. Splitting the sum into eight independent totals frees the compiler to use SIMD and made the loop 1.6 to 2.0 times faster in every run. NumPy's `sum` makes the same trade, with several partial sums added pairwise, which is also why its result can differ from a Python loop's in the last digits (Part I 1.12).

## Summary

- A NumPy array is one block of memory, a dtype and a shape. Basic slices, reshapes and transposes are views that share memory; masks, index lists and arithmetic make new arrays.
- Vectorized code moves the loop into compiled code. On the test machine a Python loop cost 14 to 22 ns per element at every size, `(a * a).sum()` 0.4 to 2.7 ns and `np.dot` 0.06 to 0.22 ns; below about 100 elements NumPy's fixed cost per call wins.
- Broadcasting stretches size-1 axes without copying, following one rule: align shapes from the right, sizes must match or be 1. It also creates silent bugs such as `(n, 1) - (n,)` becoming `(n, n)`.
- Strides map indices to bytes. Walking memory in order is several times faster than jumping, in Python and Rust alike, and a transpose costs nothing until something forces a contiguous copy.
- A Python loop pays for interpreting, boxing, indirection and the lack of vector instructions on every element, about 35 cycles where the arithmetic needs less than one.
- Element-wise array code is limited by memory bandwidth and large matrix products by arithmetic. Fewer bytes per operation, fewer temporaries, lower precision and recasting work as matrix products are the ways up the roofline.

## Cheat sheet

| Task | NumPy |
| --- | --- |
| Create | `np.array(x)`, `np.zeros((m, n))`, `np.arange(n)`, `np.linspace(a, b, k)` |
| Reproducible randomness | `rng = np.random.default_rng(0)`; `rng.normal(size=n)` |
| Inspect | `a.shape`, `a.dtype`, `a.strides`, `a.flags.c_contiguous`, `a.nbytes` |
| Select | `a[i, j]`, `a[:, j]`, `a[a > 0]`, `a[[0, 2]]` |
| Do I share memory? | `np.shares_memory(a, b)`; break the link with `b = b.copy()` |
| Reduce along an axis | `a.sum(axis=0)` (down columns), `a.mean(axis=1, keepdims=True)` |
| Conditional | `np.where(cond, x, y)`, `np.maximum(x, 0)` |
| Insert an axis | `x[:, None]`, `np.expand_dims(x, 1)` |
| Pairwise distances | `sq_p[:, None] + sq_q[None, :] - 2 * P @ Q.T`, or `scipy.spatial.distance.cdist` |
| Avoid temporaries | `np.multiply(x, 2.0, out=y)`, `np.add(y, 1.0, out=y)` |
| Make contiguous | `np.ascontiguousarray(a)` |
| Control BLAS threads | `threadpoolctl.threadpool_limits(limits=n, user_api="blas")` |
| Fast inner product | `np.dot(a, b)`, `a @ b` |

## Exercises

1. **L2.** Start from `a = np.arange(10)`. Predict `a` after `b = a[2:5]; b[:] = 0`, and again after `c = a[[6, 7, 8]]; c[:] = 7`.
2. **L2.** Vectorize `[v**2 if v > 0 else 0.0 for v in xs]` for a million normal random numbers, check that the results agree, and time both.
3. **L2.** A model returns predictions of shape `(1000, 1)` and the labels have shape `(1000,)`. What does `((pred - y) ** 2).mean()` compute, and how do you fix it?
4. **L3.** Write a softmax over each row of a `(4, 5)` matrix without a loop, stable for large inputs, and check that every row sums to 1.
5. **L3.** What are the strides of `np.zeros((10, 20, 30), dtype=np.float32)`, and of its slice `[:, ::2, :]`?
6. **L4.** The naive transposed copy in the Rust layer was more than twice as slow as NumPy's. Copy the transpose one square tile at a time instead and measure tile sizes of 16, 64 and 256.
7. **L4.** Using the roofline, estimate the time to sum a billion float32 values on a machine with 50 GB/s of bandwidth, and to multiply two 8192 × 8192 float32 matrices on a core that sustains 160 GFLOP/s.

**Answer sketches.** Exercises 1 to 5 and 7 are checked by `ch2_3_exercise_check.py`, exercise 6 by `cargo run --release --example blocked` in the `strided` crate.

1. The slice is a view, so `a` becomes `[0, 1, 0, 0, 0, 5, 6, 7, 8, 9]`. The index list makes a copy, so writing 7s into `c` leaves `a` unchanged.
2. `np.where(x > 0, x**2, 0.0)` gives the same values; over four runs the comprehension took 49 to 53 ms and `np.where` 9.3 to 10.2 ms. `np.maximum(x, 0.0) ** 2` also works.
3. `pred - y` broadcasts to shape `(1000, 1000)`, every prediction minus every label, and its mean square was 2.0635 against the true MSE of 0.0105 in the check. Use `pred.ravel()` or `pred[:, 0]`, and assert shapes where outputs meet labels.
4. `e = np.exp(z - z.max(axis=1, keepdims=True))`, then `e / e.sum(axis=1, keepdims=True)`. Subtracting the row maximum prevents overflow (Part I 1.12), and `keepdims` keeps the `(4, 1)` shape that broadcasts against `(4, 5)`. Every row sums to 1.
5. `(2400, 120, 4)`: 4 bytes per float32, 30 × 4 per step along the second axis, 20 × 120 along the first. The slice doubles the middle stride to `(2400, 240, 4)` and copies nothing.
6. Over four runs the naive copy took 135 to 154 ms and tiles of 64 took 107 to 132 ms; tiles of 16 and 256 stayed within 9 ms of tiles of 64 in every run. Within a tile, both the rows read and the rows written stay in cache. It is still slower than NumPy, a reminder to use tuned library routines before writing your own; 2.8 returns to this with ndarray.
7. A billion float32 values are 4 GB, so the sum takes at least 4 / 50 = 80 ms whatever the processor. The product needs 2 × 8192³ = 1.1 × 10¹² operations, so 6.9 s on one such core, and its intensity, 2n³ operations on 3n² four-byte numbers or about 1,365 flop per byte, puts it firmly on the compute roof.

## Interview questions

**L2. What is the difference between a view and a copy in NumPy?** A view is a new array object over the same memory, made by basic slicing, `reshape`, `.T` and similar; writing through it changes the original. A copy owns its own memory and is made by boolean masks, index lists, arithmetic and `.copy()`. `np.shares_memory` tells you which you have.

**L2. Why is vectorized NumPy faster than a Python loop?** The loop runs in compiled code over contiguous raw numbers, with no bytecode dispatch, no object allocation per element and with vector instructions. A Python loop pays all three for every element, about 35 cycles here. Vectorizing does not help tiny arrays, where NumPy's fixed cost per call dominates.

**L3. State the broadcasting rule and a bug it can cause.** Align shapes from the right; each pair of sizes must be equal or one of them 1, and missing axes count as 1; size-1 axes are stretched without copying. Subtracting a `(n,)` label vector from `(n, 1)` predictions silently produces an `(n, n)` matrix and a wrong loss.

**L3. What are strides, and why can PyTorch's `.view()` fail after a transpose?** Strides give the bytes (in PyTorch, elements) to step along each axis. A transpose swaps them, so the result is not contiguous, and a reshape that reinterprets the memory as a different shape is impossible without moving data. `.view()` refuses; `.reshape()` or `.contiguous().view()` copies.

**L4. What is arithmetic intensity, and what does the roofline model predict for a sum and a large matrix product?** Intensity is floating-point operations per byte moved to and from memory. Performance is bounded by the smaller of peak FLOP/s and bandwidth × intensity. A sum, at 0.125 flop per byte, sits on the memory roof; an n × n matrix product, at about n/12, reaches the compute roof for large n. Here: at most 4.4 GFLOP/s against 79 on one core.

**L4. Why can a vectorized or parallel sum give a slightly different answer from a sequential loop?** Floating-point addition is not associative. Using several partial sums, which SIMD, multithreading and NumPy's pairwise summation all do, changes the order of the additions and therefore the rounding. The result is usually more accurate, but not bit-identical, which matters for reproducibility tests.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html), NumPy manual | The rule with worked shape examples |
| L2–L3 | [From Python to Numpy](https://www.labri.fr/perso/nrougier/from-python-to-numpy/), Nicolas P. Rougier | A free book on memory layout, views and turning whole algorithms into array code |
| L3 | [Array programming with NumPy](https://www.nature.com/articles/s41586-020-2649-2), Harris et al., Nature 2020 | The array model behind NumPy and the libraries built on it, from its authors |
| L4 | [What Every Programmer Should Know About Memory](https://people.freebsd.org/~lstewart/articles/cpumemory.pdf), Ulrich Drepper, 2007 | Caches, cache lines and prefetching in depth; the hardware behind the Memory layout layer |
| L4 | [Roofline](https://escholarship.org/uc/item/78h8v7mr), Williams, Waterman and Patterson, Communications of the ACM 2009 | The paper that introduced the roofline model |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.2 Python for ML](02-python-for-ml.md) · [2.4 Tabular data tools →](04-tabular-data-tools.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
