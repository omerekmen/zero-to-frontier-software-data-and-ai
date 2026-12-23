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
