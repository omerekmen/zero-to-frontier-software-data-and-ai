"""Chapter 1.5 Matrix calculus: every identity in the chapter, checked numerically.

Run:  python3 ch1_5_matrix_calculus.py
Tested with Python 3.15.2 and NumPy 2.5.5.
"""
import time

import numpy as np

rng = np.random.default_rng(0)


def num_grad(f, X, h=1e-6):
    """Central-difference gradient of a scalar function f at an array X of any shape."""
    G = np.zeros_like(X)
    it = np.nditer(X, flags=["multi_index"])
    for _ in it:
        i = it.multi_index
        old = X[i]
        X[i] = old + h
        up = f(X)
        X[i] = old - h
        down = f(X)
        X[i] = old
        G[i] = (up - down) / (2 * h)
    return G


def rel_err(a, b):
    return np.linalg.norm(a - b) / max(np.linalg.norm(a) + np.linalg.norm(b), 1e-300)


n, d, k = 6, 4, 3
a, x, b = rng.normal(size=d), rng.normal(size=d), rng.normal(size=n)
A, M = rng.normal(size=(d, d)), rng.normal(size=(n, d))
Xm, Bm = rng.normal(size=(d, d)), rng.normal(size=(d, d))
S = rng.normal(size=(d, d))
S = S @ S.T + d * np.eye(d)                       # symmetric positive definite
Wm, Ym, Dm = rng.normal(size=(d, k)), rng.normal(size=(n, k)), rng.normal(size=(n, d))

# --- 1. The identity table ------------------------------------------------------
checks = [
    ("grad a^T x = a", lambda v: a @ v, x, a),
    ("grad x^T A x = (A + A^T) x", lambda v: v @ A @ v, x, (A + A.T) @ x),
    ("grad ||x||^2 = 2x", lambda v: v @ v, x, 2 * x),
    ("grad ||Mx - b||^2 = 2 M^T (Mx - b)", lambda v: np.sum((M @ v - b) ** 2), x, 2 * M.T @ (M @ x - b)),
    ("grad_X tr(BX) = B^T", lambda X: np.trace(Bm @ X), Xm, Bm.T),
    ("grad_X tr(X^T A X) = (A + A^T) X", lambda X: np.trace(X.T @ A @ X), Xm, (A + A.T) @ Xm),
    ("grad_X ||X||_F^2 = 2X", lambda X: np.sum(X**2), Xm, 2 * Xm),
    ("grad_X log det X = X^-T (X SPD)", lambda X: np.linalg.slogdet(X)[1], S.copy(), np.linalg.inv(S).T),
    ("grad_X tr(B X^-1) = -X^-T B^T X^-T", lambda X: np.trace(Bm @ np.linalg.inv(X)), S.copy(),
     -np.linalg.inv(S).T @ Bm.T @ np.linalg.inv(S).T),
    ("grad_W ||D W - Y||_F^2 = 2 D^T (D W - Y)", lambda W: np.sum((Dm @ W - Ym) ** 2), Wm.copy(),
     2 * Dm.T @ (Dm @ Wm - Ym)),
]
print("identity                                     relative error vs central differences")
for name, f, X0, G in checks:
    print(f"  {name:<42} {rel_err(num_grad(f, X0.copy()), G):.1e}")

# --- 2. Least squares and ridge: the gradient vanishes at the closed form ---------
lam = 0.5
w_ls = np.linalg.solve(Dm.T @ Dm, Dm.T @ Ym[:, 0])
w_ridge = np.linalg.solve(Dm.T @ Dm + lam * np.eye(d), Dm.T @ Ym[:, 0])
g_ls = 2 * Dm.T @ (Dm @ w_ls - Ym[:, 0])
g_ridge = 2 * Dm.T @ (Dm @ w_ridge - Ym[:, 0]) + 2 * lam * w_ridge
print(f"\nleast squares gradient at solution: {np.linalg.norm(g_ls):.1e}; ridge: {np.linalg.norm(g_ridge):.1e}")

# --- 3. Softmax Jacobian and the cross-entropy gradient ----------------------------


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


z = np.array([2.0, 1.0, 0.1])
p = softmax(z)
J = np.diag(p) - np.outer(p, p)
J_num = np.column_stack([num_grad(lambda v, i=i: softmax(v)[i], z.copy()) for i in range(3)]).T
print(f"\nsoftmax({z}) = {np.round(p, 4)}")
print("Jacobian diag(p) - p p^T =\n", np.round(J, 4), f"\nrelative error vs numeric {rel_err(J, J_num):.1e}")
y_cls = 0
ce_grad = p - np.eye(3)[y_cls]
print(f"cross-entropy gradient p - onehot(y) = {np.round(ce_grad, 4)}, "
      f"error {rel_err(ce_grad, num_grad(lambda v: -np.log(softmax(v)[y_cls]), z.copy())):.1e}")

# --- 4. A linear layer: forward and backward ------------------------------------------
X = rng.normal(size=(n, d))
W = rng.normal(size=(d, k))
bias = rng.normal(size=k)
G_out = rng.normal(size=(n, k))                       # upstream gradient dL/dY for L = sum(Y * G_out)
loss_lin = lambda W_, X_, b_: np.sum((X_ @ W_ + b_) * G_out)  # noqa: E731
dW, dX, db = X.T @ G_out, G_out @ W.T, G_out.sum(axis=0)
print("\nlinear layer Y = XW + b, upstream gradient G:")
print(f"  dW = X^T G   error {rel_err(dW, num_grad(lambda W_: loss_lin(W_, X, bias), W.copy())):.1e}")
print(f"  dX = G W^T   error {rel_err(dX, num_grad(lambda X_: loss_lin(W, X_, bias), X.copy())):.1e}")
print(f"  db = sum(G)  error {rel_err(db, num_grad(lambda b_: loss_lin(W, X, b_), bias.copy())):.1e}")

# --- 5. Scaled dot-product attention: forward and backward ---------------------------
T, dk = 5, 4
Q, K, V = rng.normal(size=(T, dk)), rng.normal(size=(T, dk)), rng.normal(size=(T, dk))
G_att = rng.normal(size=(T, dk))


def attention(Q_, K_, V_):
    Sc = Q_ @ K_.T / np.sqrt(dk)
    Sc = Sc - Sc.max(axis=1, keepdims=True)
    P_ = np.exp(Sc)
    P_ /= P_.sum(axis=1, keepdims=True)
    return P_ @ V_, P_


def attention_backward(Q_, K_, V_, dO):
    O_, P_ = attention(Q_, K_, V_)
    dV = P_.T @ dO
    dP = dO @ V_.T
    dS = P_ * (dP - np.sum(dP * P_, axis=1, keepdims=True))   # row-wise softmax backward
    dQ = dS @ K_ / np.sqrt(dk)
    dK = dS.T @ Q_ / np.sqrt(dk)
    return dQ, dK, dV


dQ, dK, dV = attention_backward(Q, K, V, G_att)
L_att = lambda Q_, K_, V_: np.sum(attention(Q_, K_, V_)[0] * G_att)  # noqa: E731
print("\nattention O = softmax(Q K^T / sqrt(d)) V:")
print(f"  dQ error {rel_err(dQ, num_grad(lambda Z: L_att(Z, K, V), Q.copy())):.1e}")
print(f"  dK error {rel_err(dK, num_grad(lambda Z: L_att(Q, Z, V), K.copy())):.1e}")
print(f"  dV error {rel_err(dV, num_grad(lambda Z: L_att(Q, K, Z), V.copy())):.1e}")

# --- 6. Gaussian maximum likelihood: the gradient in Sigma vanishes at the sample covariance
data = rng.multivariate_normal(np.zeros(3), [[2.0, 0.5, 0.0], [0.5, 1.0, 0.3], [0.0, 0.3, 1.5]], size=500)
mu = data.mean(axis=0)
C = (data - mu).T @ (data - mu) / len(data)


def neg_loglik(Sig):
    Sig = (Sig + Sig.T) / 2
    inv = np.linalg.inv(Sig)
    r = data - mu
    return 0.5 * len(data) * np.linalg.slogdet(Sig)[1] + 0.5 * np.einsum("ij,jk,ik->", r, inv, r)


g_mle = num_grad(neg_loglik, C.copy())
g_off = num_grad(neg_loglik, 1.1 * C)
print(f"\nGaussian MLE: |gradient of -log-likelihood| at the sample covariance = {np.linalg.norm(g_mle):.1e}; "
      f"at 1.1 x sample covariance = {np.linalg.norm(g_off):.1f}")

# --- 7. Implicit differentiation: x(t) solves (A + t I) x = c ------------------------
Asym = A @ A.T + np.eye(d)
c = rng.normal(size=d)
t0 = 0.3
x_of = lambda t: np.linalg.solve(Asym + t * np.eye(d), c)  # noqa: E731
dx_implicit = -np.linalg.solve(Asym + t0 * np.eye(d), x_of(t0))
dx_numeric = (x_of(t0 + 1e-6) - x_of(t0 - 1e-6)) / 2e-6
print(f"implicit derivative dx/dt = -(A + tI)^-1 x: error vs numeric {rel_err(dx_implicit, dx_numeric):.1e}")

# --- 8. What a backward pass costs: forward vs backward of a large linear layer ------
nb, din, dout = 4096, 1024, 1024
Xb = rng.normal(size=(nb, din)).astype(np.float32)
Wb = rng.normal(size=(din, dout)).astype(np.float32)
Gb = rng.normal(size=(nb, dout)).astype(np.float32)


def best(f, reps=5):
    t = []
    for _ in range(reps):
        s = time.perf_counter()
        f()
        t.append(time.perf_counter() - s)
    return min(t)


t_fwd = best(lambda: Xb @ Wb)
t_bwd = best(lambda: (Xb.T @ Gb, Gb @ Wb.T))
print(f"\nlinear layer {nb}x{din} @ {din}x{dout} in float32: forward {t_fwd * 1e3:.1f} ms, "
      f"backward (dW and dX) {t_bwd * 1e3:.1f} ms, ratio {t_bwd / t_fwd:.2f}")
