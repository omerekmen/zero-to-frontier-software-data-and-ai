"""Why linfa-bayes 0.9.0 returns non-finite log-probabilities on the digits test set: its
normalization log(sum(exp(jll))) does not subtract the maximum first. Reproduced here in
NumPy on scikit-learn's joint log-likelihoods. Run export_for_rust.py first."""

import numpy as np
from sklearn.naive_bayes import MultinomialNB

train = np.loadtxt("digits_train.csv", delimiter=",")
test = np.loadtxt("digits_test.csv", delimiter=",")
model = MultinomialNB(alpha=1.0).fit(train[:, :-1], train[:, -1].astype(int))
jll = model.predict_joint_log_proba(test[:, :-1])
reference = model.predict_log_proba(test[:, :-1])  # scikit-learn subtracts the maximum

with np.errstate(divide="ignore", invalid="ignore"):
    naive = jll - np.log(np.exp(jll).sum(axis=1, keepdims=True))
finite = np.isfinite(naive).all(axis=1)
top = jll.max(axis=1)
tiny, smallest = np.finfo(np.float64).tiny, np.nextafter(0.0, 1.0)

print(f"{len(jll)} test images; largest joint log-likelihood per image from")
print(f"  {top.min():.1f} to {top.max():.1f}")
print(
    f"log of the smallest normal double {np.log(tiny):.1f}, of the smallest subnormal"
)
print(
    f"  {np.log(smallest):.1f}; exp() of anything below {np.log(smallest) - np.log(2.0):.1f} is 0"
)
print(f"normalizing without the maximum: {(~finite).sum()} rows not finite")
for i in np.flatnonzero(finite):
    err = np.abs(naive[i] - reference[i]).max()
    print(
        f"  finite row {i}: largest jll {top[i]:.1f}, exp of it {np.exp(top[i]):.3g},"
        f" max error {err:.1e}"
    )
