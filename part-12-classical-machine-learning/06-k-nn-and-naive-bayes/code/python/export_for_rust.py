"""Write the data and scikit-learn's answers that the Rust crates check themselves against."""

import numpy as np
from sklearn.datasets import load_breast_cancer, load_digits
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler


def save(name: str, a: np.ndarray, fmt: str = "%.17g") -> None:
    np.savetxt(name, a, delimiter=",", fmt=fmt)


x, y = load_breast_cancer(return_X_y=True)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
scaler = StandardScaler().fit(x_tr)
s_tr, s_te = scaler.transform(x_tr), scaler.transform(x_te)
save("bc_train.csv", np.column_stack([s_tr, y_tr]))
save("bc_test.csv", np.column_stack([s_te, y_te]))
knn = KNeighborsClassifier(5, algorithm="brute").fit(s_tr, y_tr)
gnb = GaussianNB().fit(s_tr, y_tr)
save(
    "bc_sklearn.csv",
    np.column_stack(
        [knn.predict(s_te), gnb.predict(s_te), gnb.predict_log_proba(s_te)]
    ),
)
print(
    f"breast cancer: {len(y_tr)} train, {len(y_te)} test, {x.shape[1]} standardized features"
)
print(f"  sklearn 5-NN accuracy {(knn.predict(s_te) == y_te).mean():.4f}")
print(f"  sklearn GaussianNB accuracy {(gnb.predict(s_te) == y_te).mean():.4f}")

x, y = load_digits(return_X_y=True)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
save("digits_train.csv", np.column_stack([x_tr, y_tr]), fmt="%d")
save("digits_test.csv", np.column_stack([x_te, y_te]), fmt="%d")
mnb = MultinomialNB(alpha=1.0).fit(x_tr, y_tr)
save(
    "digits_sklearn.csv",
    np.column_stack([mnb.predict(x_te), mnb.predict_log_proba(x_te)]),
)
print(f"digits: {len(y_tr)} train, {len(y_te)} test, 64 pixel counts")
print(f"  sklearn MultinomialNB accuracy {(mnb.predict(x_te) == y_te).mean():.4f}")
