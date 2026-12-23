"""Writes the data and reference fits that the Rust crates read.

breast_cancer.csv  30 features + malignant (1/0)
randhie.csv        9 features + mdvis
digits_train.csv, digits_test.csv  64 standardized pixels + label
reference.csv      statsmodels and scikit-learn fits to compare against
"""

import numpy as np
import statsmodels.api as sm
from sklearn.datasets import load_breast_cancer, load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

bc = load_breast_cancer()
y_bc = (bc.target == 0).astype(int)
np.savetxt(
    "breast_cancer.csv",
    np.column_stack([bc.data, y_bc]),
    delimiter=",",
    header=",".join([*(n.replace(" ", "_") for n in bc.feature_names), "malignant"]),
    comments="",
    fmt="%.10g",
)

df = sm.datasets.randhie.load_pandas().data
cols = [
    "lncoins",
    "idp",
    "lpi",
    "fmde",
    "physlm",
    "disea",
    "hlthg",
    "hlthf",
    "hlthp",
    "mdvis",
]
np.savetxt(
    "randhie.csv",
    df[cols].to_numpy(),
    delimiter=",",
    header=",".join(cols),
    comments="",
    fmt="%.10g",
)

digits = load_digits()
X_tr, X_te, y_tr, y_te = train_test_split(
    digits.data, digits.target, test_size=0.25, stratify=digits.target, random_state=0
)
scaler = StandardScaler().fit(X_tr)
for name, Xs, ys in [("train", X_tr, y_tr), ("test", X_te, y_te)]:
    np.savetxt(
        f"digits_{name}.csv",
        np.column_stack([scaler.transform(Xs), ys]),
        delimiter=",",
        header=",".join([*(f"p{i}" for i in range(64)), "label"]),
        comments="",
        fmt="%.10g",
    )

# Reference fits.
rows = []
idx = [
    list(bc.feature_names).index(f)
    for f in ["mean radius", "mean texture", "mean concave points"]
]
raw3 = bc.data[:, idx]
Z3 = (raw3 - raw3.mean(axis=0)) / raw3.std(axis=0)
r3 = sm.Logit(y_bc, sm.add_constant(Z3)).fit(disp=0, tol=1e-12)
rows += [("logit3", i, v) for i, v in enumerate(r3.params)]
rows += [("logit3_se", i, v) for i, v in enumerate(r3.bse)]
Z30 = (bc.data - bc.data.mean(axis=0)) / bc.data.std(axis=0)
pen = LogisticRegression(alpha=1.0, solver="newton-cholesky", tol=1e-12).fit(Z30, y_bc)
rows += [("ridge30", i, v) for i, v in enumerate([pen.intercept_[0], *pen.coef_[0]])]
pois = sm.GLM(
    df["mdvis"], sm.add_constant(df[cols[:-1]]), family=sm.families.Poisson()
).fit(tol=1e-12)
rows += [("poisson", i, v) for i, v in enumerate(pois.params)]
sk = LogisticRegression(alpha=1.0, solver="newton-cholesky", tol=1e-12).fit(
    scaler.transform(X_tr), y_tr
)
P = sk.predict_proba(scaler.transform(X_te))
rows += [("digits_proba", i, v) for i, v in enumerate(P.ravel())]
with open("reference.csv", "w") as f:
    f.write("fit,index,value\n")
    f.writelines(f"{a},{i},{v:.17g}\n" for a, i, v in rows)
print(f"wrote breast_cancer.csv ({len(y_bc)} rows), randhie.csv ({len(df)} rows),")
print(
    f"digits_train.csv ({len(y_tr)}), digits_test.csv ({len(y_te)}), reference.csv ({len(rows)} values)"
)
