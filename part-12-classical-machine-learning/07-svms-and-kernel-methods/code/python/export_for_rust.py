"""Write the data and scikit-learn's answers that the Rust crates check themselves against,
and the synthetic data set of timings.py for the Rust timings."""

import numpy as np
from sklearn.datasets import load_breast_cancer, make_classification
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC


def save(name: str, a: np.ndarray, fmt: str = "%.17g") -> None:
    np.savetxt(name, a, delimiter=",", fmt=fmt)


x, y = load_breast_cancer(return_X_y=True)
y = np.where(y == 1, 1.0, -1.0)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
sc = StandardScaler().fit(x_tr)
s_tr, s_te = sc.transform(x_tr), sc.transform(x_te)
save("bc_train.csv", np.column_stack([s_tr, y_tr]))
save("bc_test.csv", np.column_stack([s_te, y_te]))
gamma = 1.0 / (s_tr.shape[1] * s_tr.var())
svc = SVC(C=1.0, gamma=gamma, tol=1e-3, shrinking=False).fit(s_tr, y_tr)
alpha = np.zeros(len(y_tr))
alpha[svc.support_] = np.abs(svc.dual_coef_[0])
save("bc_svc_alpha.csv", alpha)
save("bc_svc_decision.csv", svc.decision_function(s_te))
save("bc_svc_params.csv", np.array([[1.0, gamma, svc.intercept_[0]]]))
lin = LinearSVC(loss="hinge", C=1.0, dual=True, tol=1e-6, max_iter=1_000_000).fit(
    s_tr, y_tr
)
save("bc_linear_w.csv", np.append(lin.coef_[0], lin.intercept_[0]))
print(f"breast cancer: {len(y_tr)} train, {len(y_te)} test, 30 standardized features")
print(
    f"  SVC, RBF, C = 1, gamma = {gamma:.6f}: {len(svc.support_)} support vectors,"
    f" b = {svc.intercept_[0]:.6f}, test accuracy {svc.score(s_te, y_te):.4f}"
)
print(f"  LinearSVC, hinge, C = 1: test accuracy {lin.score(s_te, y_te):.4f}")

xs, ys = make_classification(
    n_samples=42_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    class_sep=1.0,
    flip_y=0.02,
    random_state=0,
)
ys = np.where(ys == 1, 1.0, -1.0)
scaler = StandardScaler().fit(xs[:32_000])
save(
    "syn_train.csv",
    np.column_stack([scaler.transform(xs[:32_000]), ys[:32_000]]),
    fmt="%.9g",
)
save(
    "syn_test.csv",
    np.column_stack([scaler.transform(xs[32_000:]), ys[32_000:]]),
    fmt="%.9g",
)
print(
    "synthetic (as in timings.py): 32,000 train, 10,000 test, 20 features, standardized on the training rows"
)
