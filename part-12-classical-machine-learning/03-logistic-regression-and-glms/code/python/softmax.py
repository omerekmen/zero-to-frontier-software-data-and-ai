"""Multiclass logistic (softmax) regression from scratch, by Newton's method.

Data: the 8x8 handwritten digits shipped with scikit-learn (1,797 images, 10 classes).
Objective, the same as scikit-learn's LogisticRegression(alpha):
    sum of cross-entropies + alpha/2 * ||W||^2   (the intercepts are not penalized)
"""

import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, log_loss
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ALPHA = 1.0  # scikit-learn's default strength


def softmax(S: np.ndarray) -> np.ndarray:
    S = S - S.max(axis=1, keepdims=True)  # same probabilities, no overflow
    E = np.exp(S)
    return E / E.sum(axis=1, keepdims=True)


def objective(X1: np.ndarray, Y: np.ndarray, W: np.ndarray) -> float:
    S = X1 @ W
    S = S - S.max(axis=1, keepdims=True)
    log_p = S - np.log(np.exp(S).sum(axis=1, keepdims=True))
    return float(-np.sum(Y * log_p) + 0.5 * ALPHA * np.sum(W[1:] ** 2))


def fit_softmax_newton(X: np.ndarray, y: np.ndarray, k: int) -> tuple[np.ndarray, int]:
    n, d = X.shape
    X1 = np.column_stack([np.ones(n), X])  # row 0 of W holds the intercepts
    Y = np.eye(k)[y]
    W = np.zeros((d + 1, k))
    pen = np.full(d + 1, ALPHA)
    pen[0] = 0.0
    for it in range(1, 51):
        P = softmax(X1 @ W)
        G = X1.T @ (P - Y) + pen[:, None] * W  # gradient, (d+1) x k
        # Hessian block (a, b) = X1^T diag(p_a (delta_ab - p_b)) X1, plus the penalty.
        H = np.zeros((k, d + 1, k, d + 1))
        for a in range(k):
            for b in range(a, k):
                s = P[:, a] * ((a == b) - P[:, b])
                block = X1.T @ (X1 * s[:, None])
                H[a, :, b, :] = block
                H[b, :, a, :] = block
        H = H.reshape(k * (d + 1), k * (d + 1))
        H += np.diag(np.tile(pen, k))
        # Adding a constant to every intercept changes nothing, so H is singular in
        # one direction; the minimum-norm step never moves along it.
        step = np.linalg.lstsq(H, G.T.reshape(-1), rcond=None)[0]
        W -= step.reshape(k, d + 1).T
        if np.max(np.abs(step)) < 1e-10:
            return W, it
    raise RuntimeError("Newton's method did not converge")


digits = load_digits()
X_tr, X_te, y_tr, y_te = train_test_split(
    digits.data, digits.target, test_size=0.25, stratify=digits.target, random_state=0
)
scaler = StandardScaler().fit(X_tr)  # the 9 pixels that never vary get scale 1
Z_tr, Z_te = scaler.transform(X_tr), scaler.transform(X_te)
k = 10
print(
    f"{len(y_tr)} training and {len(y_te)} test images, {Z_tr.shape[1]} pixels, {k} classes"
)

W, iters = fit_softmax_newton(Z_tr, y_tr, k)
print(f"Newton's method: {iters} iterations, {W.size} parameters")

sk = LogisticRegression(alpha=ALPHA, solver="newton-cholesky", tol=1e-12).fit(
    Z_tr, y_tr
)
P_ours = softmax(np.column_stack([np.ones(len(y_te)), Z_te]) @ W)
P_sk = sk.predict_proba(Z_te)
print(f"scikit-learn solver: {sk.solver_}, {int(sk.n_iter_[0])} iterations")
print(f"max |weights, ours - scikit-learn| = {np.max(np.abs(W[1:] - sk.coef_.T)):.1e}")
print(
    f"max |test probabilities, ours - scikit-learn| = {np.max(np.abs(P_ours - P_sk)):.1e}"
)
print(
    f"intercepts sum to {W[0].sum():.1e}; every pixel's 10 weights sum to at most "
    f"{np.max(np.abs(W[1:].sum(axis=1))):.1e}"
)

X1_tr = np.column_stack([np.ones(len(y_tr)), Z_tr])
print(
    f"\npenalized objective at the optimum: {objective(X1_tr, np.eye(k)[y_tr], W):.4f}"
)
pred = P_ours.argmax(axis=1)
print(
    f"test accuracy {accuracy_score(y_te, pred):.4f}; test log loss {log_loss(y_te, P_ours):.4f}"
)
cm = confusion_matrix(y_te, pred)
off = cm - np.diag(np.diag(cm))
i, j = np.unravel_index(off.argmax(), off.shape)
print(
    f"errors: {off.sum()} of {len(y_te)}; most common: true {i} read as {j} ({off[i, j]} times)"
)
conf = P_ours.max(axis=1)
print(
    f"mean confidence {conf[pred == y_te].mean():.3f} on correct, {conf[pred != y_te].mean():.3f} on wrong answers"
)
