"""A kernel SVM from scratch: the dual problem solved by SMO with the second-order working
set selection of libsvm (Fan, Chen and Lin, 2005), checked against scikit-learn's SVC."""

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer, make_moons
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

Array = NDArray[np.float64]
TAU = 1e-12  # stands in for a zero or negative curvature, as in libsvm


def rbf(a: Array, b: Array, gamma: float) -> Array:
    sq = (a**2).sum(1)[:, None] + (b**2).sum(1)[None, :] - 2 * a @ b.T
    return np.exp(-gamma * np.maximum(sq, 0.0))


def linear(a: Array, b: Array, gamma: float) -> Array:
    return a @ b.T


class SMO:
    """C-SVC dual: minimize 1/2 a'Qa - sum(a) subject to 0 <= a <= C and y'a = 0,
    where Q_ij = y_i y_j K(x_i, x_j)."""

    def __init__(self, C: float, tol: float = 1e-3, max_iter: int = 10_000_000) -> None:
        self.C, self.tol, self.max_iter = C, tol, max_iter

    def fit(self, K: Array, y: Array) -> "SMO":
        C, n = self.C, len(y)
        Q = y[:, None] * y[None, :] * K
        QD = np.diag(Q).copy()
        a = np.zeros(n)
        G = -np.ones(n)  # gradient Qa - e at a = 0
        it = 0
        while it < self.max_iter:
            up = ((y > 0) & (a < C)) | ((y < 0) & (a > 0))  # can move to raise y_t a_t
            low = ((y > 0) & (a > 0)) | ((y < 0) & (a < C))
            score = np.where(up, -y * G, -np.inf)
            i = int(np.argmax(score))
            g_max = score[i]
            g_max2 = np.max(np.where(low, y * G, -np.inf))
            if g_max + g_max2 < self.tol:  # the maximal violating pair is within tol
                break
            grad_diff = g_max + y * G
            quad = QD[i] + QD - 2 * y[i] * y * Q[i]
            quad = np.where(quad > 0, quad, TAU)
            gain = np.where(low & (grad_diff > 0), -(grad_diff**2) / quad, np.inf)
            j = int(np.argmin(gain))
            ai, aj = a[i], a[j]
            if y[i] != y[j]:
                q = max(QD[i] + QD[j] + 2 * Q[i, j], TAU)
                delta = (-G[i] - G[j]) / q
                diff = ai - aj
                a[i] += delta
                a[j] += delta
                if diff > 0:
                    if a[j] < 0:
                        a[j], a[i] = 0.0, diff
                elif a[i] < 0:
                    a[i], a[j] = 0.0, -diff
                if diff > 0:
                    if a[i] > C:
                        a[i], a[j] = C, C - diff
                elif a[j] > C:
                    a[j], a[i] = C, C + diff
            else:
                q = max(QD[i] + QD[j] - 2 * Q[i, j], TAU)
                delta = (G[i] - G[j]) / q
                total = ai + aj
                a[i] -= delta
                a[j] += delta
                if total > C:
                    if a[i] > C:
                        a[i], a[j] = C, total - C
                elif a[j] < 0:
                    a[j], a[i] = 0.0, total
                if total > C:
                    if a[j] > C:
                        a[j], a[i] = C, total - C
                elif a[i] < 0:
                    a[i], a[j] = 0.0, total
            G += Q[i] * (a[i] - ai) + Q[j] * (a[j] - aj)
            it += 1
        self.alpha, self.iterations = a, it
        self.violation = g_max + g_max2
        self.objective = 0.5 * a @ (G - 1.0)  # 1/2 a'Qa - sum(a), since G = Qa - e
        # b from the free support vectors, where y_t f(x_t) = 1 holds exactly
        yG = y * G
        free = (a > 0) & (a < C)
        if free.any():
            rho = yG[free].mean()
        else:
            at_upper, at_lower = a >= C, a <= 0
            ub = np.min(yG[(at_upper & (y < 0)) | (at_lower & (y > 0))], initial=np.inf)
            lb = np.max(
                yG[(at_upper & (y > 0)) | (at_lower & (y < 0))], initial=-np.inf
            )
            rho = (ub + lb) / 2
        self.b = -rho
        self.y = y
        return self

    def decision(self, K_test: Array) -> Array:
        """K_test[t, i] = K(x_test_t, x_i) for the training points x_i."""
        return K_test @ (self.alpha * self.y) + self.b


def compare(
    name: str,
    x_tr: Array,
    y_tr: Array,
    x_te: Array,
    y_te: Array,
    kernel: str,
    C: float,
    gamma: float,
) -> None:
    kern = rbf if kernel == "rbf" else linear
    ours = SMO(C=C).fit(kern(x_tr, x_tr, gamma), y_tr)
    sk = SVC(C=C, kernel=kernel, gamma=gamma, tol=1e-3, shrinking=False).fit(x_tr, y_tr)
    a_sk = np.zeros(len(y_tr))
    a_sk[sk.support_] = np.abs(sk.dual_coef_[0])
    Q = y_tr[:, None] * y_tr[None, :] * kern(x_tr, x_tr, gamma)
    obj_sk = 0.5 * a_sk @ Q @ a_sk - a_sk.sum()
    f_ours = ours.decision(kern(x_te, x_tr, gamma))
    f_sk = sk.decision_function(x_te)
    sv = ours.alpha > 1e-8
    bound = ours.alpha >= C - 1e-8
    print(
        f"{name}: {len(y_tr)} training points, {kernel} kernel, C = {C}, gamma = {gamma:.4g}"
    )
    print("                       from scratch   scikit-learn")
    print(f"   iterations          {ours.iterations:12d}   {sk.n_iter_[0]:12d}")
    print(f"   dual objective      {ours.objective:12.6f}   {obj_sk:12.6f}")
    print(f"   support vectors     {sv.sum():12d}   {len(sk.support_):12d}")
    print(f"     of them at C      {bound.sum():12d}   {(a_sk >= C - 1e-8).sum():12d}")
    print(f"   b                   {ours.b:12.6f}   {sk.intercept_[0]:12.6f}")
    acc_o, acc_s = (np.sign(f_ours) == y_te).mean(), (sk.predict(x_te) == y_te).mean()
    print(f"   test accuracy       {acc_o:12.4f}   {acc_s:12.4f}")
    agree = (np.sign(f_ours) == np.sign(f_sk)).sum()
    print(
        f"   test predictions agree on {agree}/{len(y_te)}; max |f diff| {np.abs(f_ours - f_sk).max():.1e};"
        f" final KKT violation {ours.violation:.1e}"
    )


x, y = load_breast_cancer(return_X_y=True)
y = np.where(y == 1, 1.0, -1.0)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
sc = StandardScaler().fit(x_tr)
s_tr, s_te = sc.transform(x_tr), sc.transform(x_te)
gamma = 1.0 / (s_tr.shape[1] * s_tr.var())  # scikit-learn's gamma="scale"
print("1. Breast cancer, standardized\n")
compare("RBF", s_tr, y_tr, s_te, y_te, "rbf", 1.0, gamma)
print()
compare("Linear", s_tr, y_tr, s_te, y_te, "linear", 1.0, 0.0)

print("\n2. Two moons, noise 0.25\n")
xm, ym = make_moons(n_samples=600, noise=0.25, random_state=0)
ym = np.where(ym == 1, 1.0, -1.0)
m_tr, m_te, ym_tr, ym_te = train_test_split(xm, ym, test_size=0.5, random_state=0)
compare("RBF", m_tr, ym_tr, m_te, ym_te, "rbf", 10.0, 1.0)

print("\n3. Tolerance against work and accuracy (breast cancer, RBF, C = 1)")
print("       tol   iterations   dual objective   max |f - f(tol=1e-8)| on test")
K_tr, K_te = rbf(s_tr, s_tr, gamma), rbf(s_te, s_tr, gamma)
ref = SMO(C=1.0, tol=1e-8).fit(K_tr, y_tr)
f_ref = ref.decision(K_te)
for tol in (1e-1, 1e-2, 1e-3, 1e-5, 1e-8):
    m = SMO(C=1.0, tol=tol).fit(K_tr, y_tr)
    print(
        f"   {tol:7.0e}   {m.iterations:10d}   {m.objective:14.8f}   {np.abs(m.decision(K_te) - f_ref).max():.1e}"
    )
