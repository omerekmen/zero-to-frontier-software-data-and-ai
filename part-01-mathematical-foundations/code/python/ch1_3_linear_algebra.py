"""Chapter 1.3 Linear algebra in depth: eigenvalues, SVD, PCA, low rank, randomized SVD.

Run:  python3 ch1_3_linear_algebra.py
Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0.
"""
import time

import numpy as np
from scipy.integrate import quad
from scipy.sparse.linalg import LinearOperator, eigsh
from sklearn.datasets import load_digits
from sklearn.decomposition import PCA
from sklearn.utils.extmath import randomized_svd

np.set_printoptions(precision=4, suppress=True)
rng = np.random.default_rng(0)

# --- 1. Eigenvalues and eigenvectors ----------------------------------------
A = np.array([[2.0, 1.0], [1.0, 2.0]])
lam, V = np.linalg.eigh(A)                     # eigh: for symmetric matrices, ascending order
print("eigenvalues of [[2,1],[1,2]]:", lam)
print("eigenvectors (columns):\n", V)
print("trace =", np.trace(A), "= sum of eigenvalues", lam.sum(),
      "| det =", round(np.linalg.det(A), 6), "= product", lam.prod())
A10 = V @ np.diag(lam**10) @ V.T               # powers through the eigendecomposition
print("A^10 via eigenvalues:\n", A10, "\nmatches matrix_power:", np.allclose(A10, np.linalg.matrix_power(A, 10)))

R = np.array([[0.0, -1.0], [1.0, 0.0]])        # 90-degree rotation: no real eigenvectors
print("eigenvalues of a rotation:", np.linalg.eigvals(R))

# A Markov chain: column j holds the probabilities of moving from state j.
P = np.array([[0.9, 0.2, 0.1],
              [0.05, 0.7, 0.3],
              [0.05, 0.1, 0.6]])
w, U = np.linalg.eig(P)
k = np.argmin(np.abs(w - 1.0))
pi = np.real(U[:, k] / U[:, k].sum())
print("\nMarkov chain eigenvalues:", np.round(np.real(w), 4), "| stationary distribution:", pi)
print("P @ pi == pi:", np.allclose(P @ pi, pi), "| P^50 @ (1,0,0) =", np.linalg.matrix_power(P, 50) @ [1, 0, 0])

# --- 2. Symmetric matrices: the spectral theorem ------------------------------
M = rng.normal(size=(5, 5))
S = M + M.T
lam_s, Q = np.linalg.eigh(S)
print("\nsymmetric 5x5: Q^T Q = I:", np.allclose(Q.T @ Q, np.eye(5)),
      "| Q diag(lam) Q^T = S:", np.allclose(Q @ np.diag(lam_s) @ Q.T, S))
C = M.T @ M                                       # a Gram matrix is positive semidefinite
print("eigenvalues of M^T M (all >= 0):", np.linalg.eigvalsh(C))

# --- 3. The singular value decomposition -------------------------------------
B = np.array([[3.0, 0.0], [4.0, 5.0]])
Ub, sb, Vtb = np.linalg.svd(B)
print("\nSVD of [[3,0],[4,5]]: singular values", sb, "| squares", sb**2,
      "| eigenvalues of B^T B", np.linalg.eigvalsh(B.T @ B)[::-1])
print("U =\n", Ub, "\nV^T =\n", Vtb, "\nU S V^T = B:", np.allclose(Ub @ np.diag(sb) @ Vtb, B))
print("condition number sigma_max / sigma_min =", round(sb[0] / sb[1], 4), "=", round(np.linalg.cond(B), 4))

# Unit circle -> ellipse, for the chapter's drawing.
theta = np.linspace(0, 2 * np.pi, 49)
circle = np.vstack([np.cos(theta), np.sin(theta)])
ellipse = B @ circle
print("ellipse half-axes = singular values:", np.round(np.linalg.norm(ellipse, axis=0).max(), 4),
      np.round(np.linalg.norm(ellipse, axis=0).min(), 4), "(sampled on 49 points)")

# Pseudo-inverse: the minimum-norm solution of an underdetermined system.
Aw = np.array([[1.0, 1.0, 1.0]])               # one equation, three unknowns: x1 + x2 + x3 = 3
bw = np.array([3.0])
x_min = np.linalg.pinv(Aw) @ bw
print("\nmin-norm solution of x1+x2+x3=3:", x_min, "norm", round(np.linalg.norm(x_min), 4),
      "| another solution (3,0,0) has norm 3.0")

# --- 4. PCA on real data: 1,797 handwritten digits, 64 pixels each -----------
X = load_digits().data                          # shape (1797, 64), pixel values 0..16
Xc = X - X.mean(axis=0)
Ux, sx, Vtx = np.linalg.svd(Xc, full_matrices=False)
var = sx**2 / (X.shape[0] - 1)                  # variance along each principal direction
ratio = var / var.sum()
cum = np.cumsum(ratio)
print(f"\ndigits: shape {X.shape}, rank of centred data {np.linalg.matrix_rank(Xc)}")
print("variance explained by the first 5 components:", np.round(ratio[:5], 4))
for target in (0.5, 0.8, 0.9, 0.95, 0.99):
    print(f"  components needed for {target:.0%}: {np.searchsorted(cum, target) + 1}")
pca = PCA(n_components=10, svd_solver="full").fit(X)
print("matches scikit-learn PCA:", np.allclose(pca.explained_variance_ratio_, ratio[:10]))

# Eckart-Young: the rank-k truncation error equals the discarded singular values.
for kk in (2, 10, 21, 40):
    Xk = (Ux[:, :kk] * sx[:kk]) @ Vtx[:kk]
    err = np.linalg.norm(Xc - Xk) ** 2
    print(f"  rank {kk:2d}: ||X - X_k||_F^2 = {err:12.1f}, sum of discarded sigma^2 = {np.sum(sx[kk:]**2):12.1f}")
print("cumulative ratio rows for the chart:", ", ".join(f"{c:.4f}" for c in cum))
np.savetxt("digits_cov.csv", Xc.T @ Xc / (X.shape[0] - 1), delimiter=",")   # read by the Rust example

# --- 5. Power iteration for the top eigenvector --------------------------------
Cov = Xc.T @ Xc / (X.shape[0] - 1)
evals, evecs = np.linalg.eigh(Cov)
evals, top = evals[::-1], evecs[:, -1]
v = rng.normal(size=64)
v /= np.linalg.norm(v)
first_exact = None
print()
for it in range(1, 201):
    v = Cov @ v
    v /= np.linalg.norm(v)
    lam_est = v @ Cov @ v
    if first_exact is None and abs(lam_est - evals[0]) < 1e-6 * evals[0]:
        first_exact = it
    if it in (10, 50, 100, 200):
        ang = np.degrees(np.arccos(min(1.0, abs(v @ top))))
        print(f"power iteration step {it:3d}: lambda = {lam_est:.6f}, angle to true eigenvector {ang:.2e} degrees")
print(f"eigh gives {evals[0]:.6f}; lambda correct to 1e-6 (relative) from step {first_exact}; "
      f"ratio lambda2/lambda1 = {evals[1] / evals[0]:.4f}")

# --- 6. Randomized SVD versus full SVD on a large low-rank matrix ------------


def rsvd(Amat, k, oversample=10, power_iters=2, seed=0):
    """Halko-Martinsson-Tropp randomized SVD: sketch, orthonormalize, then a small exact SVD."""
    g = np.random.default_rng(seed)
    Om = g.normal(size=(Amat.shape[1], k + oversample))
    Yk = Amat @ Om
    for _ in range(power_iters):             # power iterations sharpen a slowly decaying spectrum
        Yk = Amat @ (Amat.T @ np.linalg.qr(Yk)[0])
    Qk = np.linalg.qr(Yk)[0]
    Ub_small, s_k, Vt_k = np.linalg.svd(Qk.T @ Amat, full_matrices=False)
    return (Qk @ Ub_small)[:, :k], s_k[:k], Vt_k[:k]


m, n_, r = 4000, 2000, 20
L = rng.normal(size=(m, r)) @ np.diag(np.linspace(100, 10, r)) @ rng.normal(size=(r, n_)) / np.sqrt(n_)
Big = L + 0.1 * rng.normal(size=(m, n_))
t0 = time.perf_counter()
s_full = np.linalg.svd(Big, compute_uv=False)
t_full = time.perf_counter() - t0
t0 = time.perf_counter()
_, s_rand, _ = rsvd(Big, 10)
t_rand = time.perf_counter() - t0
t0 = time.perf_counter()
_, s_skl, _ = randomized_svd(Big, 10, random_state=0)
t_skl = time.perf_counter() - t0
print(f"\n{m}x{n_} rank-{r} plus noise: full SVD {t_full:.2f} s, our randomized SVD {t_rand:.3f} s, "
      f"scikit-learn {t_skl:.3f} s")
print("top 5 singular values, full:", np.round(s_full[:5], 4))
print("top 5 singular values, ours:", np.round(s_rand[:5], 4))
print("largest relative error in top 10:", f"{np.max(np.abs(s_rand - s_full[:10]) / s_full[:10]):.1e}")

# --- 7. Small eigengap, unstable eigenvectors (Davis-Kahan in action) --------
for gap in (1.0, 1e-3):
    D = np.diag([1.0 + gap, 1.0])
    E = 1e-4 * np.array([[0.0, 1.0], [1.0, 0.0]])
    _, Vd = np.linalg.eigh(D + E)
    angle = np.degrees(np.arccos(abs(Vd[:, 1] @ [1.0, 0.0])))
    print(f"gap {gap:g}: a perturbation of size 1e-4 turns the top eigenvector by {angle:.4f} degrees")

# --- 8. Marchenko-Pastur: eigenvalues of pure-noise covariance ----------------
n_s, d = 2000, 500
Z = rng.normal(size=(n_s, d))
ev = np.linalg.eigvalsh(Z.T @ Z / n_s)
gamma = d / n_s
print(f"\nnoise only, n={n_s}, d={d}: true covariance is I (all eigenvalues 1)")
print(f"sample eigenvalues range [{ev.min():.4f}, {ev.max():.4f}]; "
      f"Marchenko-Pastur edges [{(1 - gamma**0.5)**2:.4f}, {(1 + gamma**0.5)**2:.4f}]")
counts, edges = np.histogram(ev, bins=20, range=(0.0, 2.5))
print("histogram counts:", counts.tolist())
lo_e, hi_e = (1 - gamma**0.5) ** 2, (1 + gamma**0.5) ** 2


def mp_density(x):
    return np.sqrt(max((hi_e - x) * (x - lo_e), 0.0)) / (2 * np.pi * gamma * x)


expected = [d * quad(mp_density, max(a_, lo_e), min(b_, hi_e))[0] if b_ > lo_e and a_ < hi_e else 0.0
            for a_, b_ in zip(edges[:-1], edges[1:])]
print("Marchenko-Pastur expected counts:", [round(e, 1) for e in expected])

# --- 9. Cross-check the Rust example and compare with Lanczos (ARPACK) --------
state, mask, vals = 42, (1 << 64) - 1, []
for _ in range(1000 * 100):              # the same generator as the Rust code
    state = (state * 6364136223846793005 + 1442695040888963407) & mask
    vals.append((state >> 11) / float(1 << 53) - 0.5)
G = np.array(vals).reshape(1000, 100)
gram = G @ G.T
print("\nRust example cross-check, top 3 eigenvalues of G G^T:", np.round(np.linalg.eigvalsh(G.T @ G)[::-1][:3], 4))
t0 = time.perf_counter()
np.linalg.eigvalsh(gram)
t_full = time.perf_counter() - t0
count = {"n": 0}


def matvec(x):
    count["n"] += 1
    return gram @ x


op = LinearOperator(gram.shape, matvec=matvec, dtype=float)
t0 = time.perf_counter()
top3 = eigsh(op, k=3, which="LA", tol=1e-8, return_eigenvectors=False)
t_lanczos = time.perf_counter() - t0
print(f"full eigvalsh {t_full * 1e3:.0f} ms; Lanczos (eigsh) top 3 {np.round(np.sort(top3)[::-1], 4)} "
      f"in {t_lanczos * 1e3:.0f} ms using {count['n']} matrix-vector products")
