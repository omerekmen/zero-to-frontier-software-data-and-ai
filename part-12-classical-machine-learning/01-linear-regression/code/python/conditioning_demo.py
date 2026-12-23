"""Normal equations lose accuracy on ill-conditioned problems; QR and SVD do not."""
import numpy as np

rng = np.random.default_rng(seed=1)
n = 200
x = np.linspace(0.0, 1.0, n)
X = np.vander(x, 8, increasing=True)              # polynomial features 1, x, ..., x^7
w_true = rng.normal(size=8)
y = X @ w_true                                    # no noise: the exact answer is w_true

print(f"cond(X)     = {np.linalg.cond(X):.1e}")
print(f"cond(X^T X) = {np.linalg.cond(X.T @ X):.1e}")

w_normal = np.linalg.solve(X.T @ X, X.T @ y)      # normal equations
Q, R = np.linalg.qr(X)                            # QR
w_qr = np.linalg.solve(R, Q.T @ y)
w_svd, *_ = np.linalg.lstsq(X, y, rcond=None)     # SVD

for name, w in [("normal equations", w_normal), ("QR", w_qr), ("SVD (lstsq)", w_svd)]:
    rel_err = np.linalg.norm(w - w_true) / np.linalg.norm(w_true)
    print(f"{name:17s} relative error in w = {rel_err:.1e}")
