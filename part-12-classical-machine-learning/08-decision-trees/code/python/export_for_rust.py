"""Write the data and scikit-learn's answers that the Rust crates read: the breast-cancer
split, the digits, and the synthetic data of timings.py as raw little-endian float32."""

import numpy as np
from sklearn.datasets import load_breast_cancer, load_digits, make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

x, y = load_breast_cancer(return_X_y=True)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
np.savetxt("bc_train.csv", np.column_stack([x_tr, y_tr]), delimiter=",", fmt="%.9g")
np.savetxt("bc_test.csv", np.column_stack([x_te, y_te]), delimiter=",", fmt="%.9g")
for crit in ("gini", "entropy"):
    tree = DecisionTreeClassifier(criterion=crit, random_state=0).fit(x_tr, y_tr)
    np.savetxt(f"bc_sklearn_{crit}_pred.csv", tree.predict(x_te), fmt="%d")
    print(
        f"breast cancer, {crit}: {tree.tree_.node_count} nodes, {tree.get_n_leaves()} leaves,"
        f" depth {tree.get_depth()}, test accuracy {tree.score(x_te, y_te):.4f}"
    )

xd, yd = load_digits(return_X_y=True)
np.savetxt("digits.csv", np.column_stack([xd, yd]), delimiter=",", fmt="%d")
tree = DecisionTreeClassifier(random_state=0).fit(xd, yd)
print(
    f"digits: {len(yd)} images, fully grown tree: {tree.get_n_leaves()} leaves,"
    f" training accuracy {tree.score(xd, yd):.4f}"
)

xs, ys = make_classification(
    n_samples=1_100_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    flip_y=0.05,
    random_state=0,
)  # the data of timings.py
xs.astype("<f4").tofile("syn_x.f32")
ys.astype(np.uint8).tofile("syn_y.u8")
print(
    f"synthetic: {xs.shape[0]:,} rows x {xs.shape[1]} features -> syn_x.f32, syn_y.u8"
)
