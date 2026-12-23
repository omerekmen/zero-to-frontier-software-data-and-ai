"""Chapter 1.2 Vectors and matrices: every computation in the chapter.

Run:  python3 ch1_2_vectors_matrices.py
Tested with Python 3.15.2 and NumPy 2.5.5.
"""
import time

import numpy as np

np.set_printoptions(precision=4, suppress=True)

# --- 1. Vectors: add, scale, dot, norms, angle ----------------------------
u = np.array([3.0, 4.0])
v = np.array([1.0, 2.0])
print("u + v =", u + v, "| 2u =", 2 * u, "| u . v =", u @ v)
print("norms of u: L1 =", np.linalg.norm(u, 1), "L2 =", np.linalg.norm(u), "Linf =", np.linalg.norm(u, np.inf))
cos_uv = (u @ v) / (np.linalg.norm(u) * np.linalg.norm(v))
print(f"cos(angle) = {cos_uv:.4f}, angle = {np.degrees(np.arccos(cos_uv)):.2f} degrees")

# Cosine similarity of word-count vectors over the vocabulary [model, data, train, cat, dog].
doc_a = np.array([3, 2, 1, 0, 0])   # "model model model data data train"
doc_b = np.array([1, 1, 1, 0, 0])   # "model data train"
doc_c = np.array([0, 0, 0, 2, 3])   # "cat cat dog dog dog"


def cosine(a, b):
    return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b))


print(f"cosine(a, b) = {cosine(doc_a, doc_b):.4f} | cosine(a, c) = {cosine(doc_a, doc_c):.4f}")

# Cauchy-Schwarz |x . y| <= ||x|| ||y|| on 100,000 random pairs in R^50.
rng = np.random.default_rng(0)
X = rng.normal(size=(100_000, 50))
Y = rng.normal(size=(100_000, 50))
ratio = np.abs(np.sum(X * Y, axis=1)) / (np.linalg.norm(X, axis=1) * np.linalg.norm(Y, axis=1))
print(f"Cauchy-Schwarz: largest |x.y| / (|x||y|) over 100,000 pairs = {ratio.max():.4f}")

# Projection of v onto the line through u.
proj = (u @ v) / (u @ u) * u
print("projection of v onto u =", proj, "| residual . u =", abs(round(float((v - proj) @ u), 12)))

# --- 2. Matrices: two views of A @ x, products, transpose -----------------
A = np.array([[2.0, 1.0], [1.0, 3.0]])
B = np.array([[0.0, -1.0], [1.0, 0.0]])          # rotation by 90 degrees
x = np.array([1.0, 2.0])
row_view = np.array([A[0] @ x, A[1] @ x])           # dot each row with x
col_view = x[0] * A[:, 0] + x[1] * A[:, 1]          # combine the columns
print("\nA @ x =", A @ x, "| row view:", row_view, "| column view:", col_view)
print("AB =\n", A @ B, "\nBA =\n", B @ A)
print("(AB)^T == B^T A^T:", np.allclose((A @ B).T, B.T @ A.T))

# --- 3. Determinant, inverse, solving ------------------------------------
print("\ndet(A) =", round(np.linalg.det(A), 6), "| inverse of A =\n", np.linalg.inv(A))
b = np.array([5.0, 10.0])
print("solve A z = b:", np.linalg.solve(A, b))
corners = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
print("unit square corners mapped by A:\n", corners @ A.T)

# Rank and null space.
C = np.array([[1.0, 2.0, 3.0], [2.0, 4.0, 6.0], [1.0, 0.0, 1.0]])
print("\nrank(C) =", np.linalg.matrix_rank(C))
null_vec = np.array([1.0, 1.0, -1.0])
print("C @ (1, 1, -1) =", C @ null_vec)

# solve() versus inv() on a badly conditioned matrix (the 12 x 12 Hilbert matrix).
n = 12
H = 1.0 / (np.arange(n)[:, None] + np.arange(n)[None, :] + 1.0)
z_true = np.ones(n)
rhs = H @ z_true
z_solve = np.linalg.solve(H, rhs)
z_inv = np.linalg.inv(H) @ rhs
print(f"Hilbert 12x12: residual |Hz - b| solve = {np.linalg.norm(H @ z_solve - rhs):.1e}, "
      f"inv = {np.linalg.norm(H @ z_inv - rhs):.1e}")
print(f"  error in z: solve = {np.linalg.norm(z_solve - z_true):.1e}, inv = {np.linalg.norm(z_inv - z_true):.1e}, "
      f"condition number = {np.linalg.cond(H):.1e}")

# --- 4. Shapes and broadcasting ------------------------------------------
y = np.array([1.0, 2.0, 3.0])            # shape (3,)
y_hat = np.array([[1.5], [2.0], [2.0]])  # shape (3, 1), e.g. a model's column output
print("\nshapes:", y.shape, y_hat.shape, "-> (y - y_hat) has shape", (y - y_hat).shape)
print("wrong MSE (broadcast to 3x3):", round(float(np.mean((y - y_hat) ** 2)), 4),
      "| right MSE:", round(float(np.mean((y - y_hat.ravel()) ** 2)), 4))

# --- 5. Why vectorize: loops versus NumPy ----------------------------------
a = rng.normal(size=1_000_000)
c = rng.normal(size=1_000_000)
t0 = time.perf_counter()
s = 0.0
for i in range(a.size):
    s += a[i] * c[i]
t_loop = time.perf_counter() - t0
t0 = time.perf_counter()
s_np = a @ c
t_np = time.perf_counter() - t0
print(f"\ndot of 1e6: loop {t_loop * 1e3:.0f} ms, NumPy {t_np * 1e3:.2f} ms, "
      f"same answer: {np.isclose(s, s_np)}")

m = 100
P = rng.normal(size=(m, m))
Q = rng.normal(size=(m, m))
t0 = time.perf_counter()
R = [[sum(P[i, k] * Q[k, j] for k in range(m)) for j in range(m)] for i in range(m)]
t_loop = time.perf_counter() - t0
t0 = time.perf_counter()
R_np = P @ Q
t_np = time.perf_counter() - t0
print(f"100x100 matmul: loop {t_loop * 1e3:.0f} ms, NumPy {t_np * 1e3:.3f} ms, "
      f"max diff {np.max(np.abs(np.array(R) - R_np)):.1e}")

# --- 6. A batch of examples is a matrix: predictions for many inputs at once
X_batch = rng.normal(size=(5, 3))       # 5 examples, 3 features
w = np.array([0.5, -1.0, 2.0])
bias = 0.1
print("\npredictions X w + b for a batch of 5:", X_batch @ w + bias)

# --- 7. Worked example: the best line through three points ----------------
Xd = np.array([[1.0, 0.0], [1.0, 1.0], [1.0, 2.0]])   # column of ones (intercept), then x
yd = np.array([1.0, 3.0, 4.0])
G = Xd.T @ Xd
print("\nX^T X =\n", G, "\nX^T y =", Xd.T @ yd, "| det(X^T X) =", round(np.linalg.det(G), 6))
w_hat = np.linalg.solve(G, Xd.T @ yd)
resid = yd - Xd @ w_hat
print("w =", w_hat, "| residuals =", resid, "| X^T residuals =", np.round(Xd.T @ resid, 12) + 0.0)
