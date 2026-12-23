"""Gaussian, multinomial and Bernoulli naive Bayes from scratch, checked against
scikit-learn, with the smoothing parameter and the effect of rescaling features."""

from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.special import logsumexp
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB, GaussianNB, MultinomialNB
from sklearn.preprocessing import StandardScaler

Array = NDArray[np.float64]


class NaiveBayes:
    """Shared prediction code: subclasses fill in the joint log-likelihood."""

    classes: NDArray[np.int64]
    log_prior: Array

    def _set_classes(self, y: NDArray[np.int64]) -> NDArray[np.intp]:
        self.classes, idx = np.unique(y, return_inverse=True)
        self.log_prior = np.log(np.bincount(idx) / len(y))
        return idx

    def joint_log_likelihood(self, x: Array) -> Array:
        raise NotImplementedError

    def predict_log_proba(self, x: Array) -> Array:
        jll = self.joint_log_likelihood(x)
        return jll - logsumexp(jll, axis=1, keepdims=True)  # normalize in log space

    def predict(self, x: Array) -> NDArray[np.int64]:
        return self.classes[self.joint_log_likelihood(x).argmax(axis=1)]


class Gaussian(NaiveBayes):
    def __init__(self, var_smoothing: float = 1e-9) -> None:
        self.var_smoothing = var_smoothing

    def fit(self, x: Array, y: NDArray[np.int64]) -> "Gaussian":
        idx = self._set_classes(y)
        eps = self.var_smoothing * x.var(axis=0).max()  # keeps variances above zero
        self.mean = np.array(
            [x[idx == c].mean(axis=0) for c in range(len(self.classes))]
        )
        self.var = np.array([x[idx == c].var(axis=0) for c in range(len(self.classes))])
        self.var += eps
        return self

    def joint_log_likelihood(self, x: Array) -> Array:
        out = []
        for c in range(len(self.classes)):
            ll = -0.5 * np.log(2 * np.pi * self.var[c]).sum()
            ll = ll - 0.5 * (((x - self.mean[c]) ** 2) / self.var[c]).sum(axis=1)
            out.append(self.log_prior[c] + ll)
        return np.column_stack(out)


class Multinomial(NaiveBayes):
    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = alpha

    def fit(self, x: Array, y: NDArray[np.int64]) -> "Multinomial":
        idx = self._set_classes(y)
        counts = np.array([x[idx == c].sum(axis=0) for c in range(len(self.classes))])
        smoothed = counts + self.alpha
        self.log_p = np.log(smoothed / smoothed.sum(axis=1, keepdims=True))
        return self

    def joint_log_likelihood(self, x: Array) -> Array:
        return x @ self.log_p.T + self.log_prior


class Bernoulli(NaiveBayes):
    def __init__(self, alpha: float = 1.0, threshold: float = 0.0) -> None:
        self.alpha, self.threshold = alpha, threshold

    def fit(self, x: Array, y: NDArray[np.int64]) -> "Bernoulli":
        idx = self._set_classes(y)
        b = (x > self.threshold).astype(float)
        k = len(self.classes)
        on = np.array([b[idx == c].sum(axis=0) for c in range(k)])
        n = np.bincount(idx).astype(float)[:, None]
        p = (on + self.alpha) / (n + 2 * self.alpha)
        self.log_p, self.log_q = np.log(p), np.log1p(-p)
        return self

    def joint_log_likelihood(self, x: Array) -> Array:
        b = (x > self.threshold).astype(float)
        return b @ self.log_p.T + (1 - b) @ self.log_q.T + self.log_prior


def compare(
    name: str,
    mine: NaiveBayes,
    ref: Any,  # a scikit-learn naive Bayes estimator
    x_tr: Array,
    y_tr: NDArray[np.int64],
    x_te: Array,
    y_te: NDArray[np.int64],
) -> None:
    ref.fit(x_tr, y_tr)
    pred = mine.predict(x_te)
    ref_pred = ref.predict(x_te)
    diff = np.abs(mine.predict_log_proba(x_te) - ref.predict_log_proba(x_te)).max()
    print(
        f"   {name:30} accuracy {(pred == y_te).mean():.4f}  "
        f"agree {(pred == ref_pred).mean():.3f}  max |log-proba diff| {diff:.1e}"
    )


def split(
    x: Array, y: NDArray[np.int64]
) -> tuple[Array, Array, NDArray[np.int64], NDArray[np.int64]]:
    a, b, c, d = train_test_split(x, y, test_size=0.3, stratify=y, random_state=0)
    return a, b, c, d


print("1. Gaussian naive Bayes, from scratch against sklearn.naive_bayes.GaussianNB")
for name, loader in (("breast cancer", load_breast_cancer), ("wine", load_wine)):
    x_tr, x_te, y_tr, y_te = split(*loader(return_X_y=True))
    g = Gaussian().fit(x_tr, y_tr)
    compare(name, g, GaussianNB(), x_tr, y_tr, x_te, y_te)
    scaler = StandardScaler().fit(x_tr)
    g_std = Gaussian().fit(scaler.transform(x_tr), y_tr)
    same = (g_std.predict(scaler.transform(x_te)) == g.predict(x_te)).mean()
    lp_diff = np.abs(
        g_std.predict_log_proba(scaler.transform(x_te)) - g.predict_log_proba(x_te)
    ).max()
    print(
        f"   {'':30} standardized first: accuracy "
        f"{(g_std.predict(scaler.transform(x_te)) == y_te).mean():.4f}, same predictions "
        f"{same:.3f}, max |log-proba change| {lp_diff:.1e}"
    )
    eps = 1e-9 * x_tr.var(axis=0).max()
    print(
        f"   {'':30} var_smoothing adds {eps:.1e} to every variance; "
        f"smallest per-class variance {(g.var - eps).min():.1e}"
    )
    g0 = Gaussian(var_smoothing=0.0).fit(x_tr, y_tr)
    g0_std = Gaussian(var_smoothing=0.0).fit(scaler.transform(x_tr), y_tr)
    lp0 = np.abs(
        g0_std.predict_log_proba(scaler.transform(x_te)) - g0.predict_log_proba(x_te)
    ).max()
    print(f"   {'':30} with var_smoothing 0: max |log-proba change| {lp0:.1e}")
    top = np.exp(g.predict_log_proba(x_te)).max(axis=1)
    print(
        f"   {'':30} test points with top probability > 0.999: {(top > 0.999).mean():.3f}"
    )


print("\n2. Multinomial and Bernoulli naive Bayes on the digits (pixel values 0-16)")
x_tr, x_te, y_tr, y_te = split(*load_digits(return_X_y=True))
compare(
    "multinomial, alpha 1",
    Multinomial(1.0).fit(x_tr, y_tr),
    MultinomialNB(alpha=1.0),
    x_tr,
    y_tr,
    x_te,
    y_te,
)
compare(
    "Bernoulli (pixel > 0), alpha 1",
    Bernoulli(1.0).fit(x_tr, y_tr),
    BernoulliNB(alpha=1.0),
    x_tr,
    y_tr,
    x_te,
    y_te,
)
compare(
    "Bernoulli (pixel > 7), alpha 1",
    Bernoulli(1.0, 7.0).fit(x_tr, y_tr),
    BernoulliNB(alpha=1.0, binarize=7.0),
    x_tr,
    y_tr,
    x_te,
    y_te,
)
compare("Gaussian", Gaussian().fit(x_tr, y_tr), GaussianNB(), x_tr, y_tr, x_te, y_te)

print("\n3. Smoothing: test accuracy on the digits against alpha")
print("      alpha  multinomial  Bernoulli (>7)")
for alpha in (1e-10, 1e-3, 0.1, 1.0, 10.0, 100.0):
    m = (Multinomial(alpha).fit(x_tr, y_tr).predict(x_te) == y_te).mean()
    b = (Bernoulli(alpha, 7.0).fit(x_tr, y_tr).predict(x_te) == y_te).mean()
    print(f"   {alpha:8.0e}  {m:11.4f}  {b:14.4f}")

print("\n4. What the Gaussian model sees: per-class variance of two digit pixels")
g = Gaussian().fit(x_tr, y_tr)
for pixel in (0, 36):
    v = g.var[:, pixel]
    print(f"   pixel {pixel:2}: variances from {v.min():.2e} to {v.max():.2e}")
