"""Data and reference answers for the Rust crates: the digits with scikit-learn's principal
components and the start of t-SNE, a mixture of three signals with scikit-learn's FastICA, and
the pictures of clothes with their first 50 components as raw little-endian float32."""

import numpy as np
from sklearn.decomposition import PCA, FastICA

from data import Array, clothes, digits
from heartbeat import MIXING, signals
from tsne import start


def save(name: str, a: Array, digits: int = 17) -> None:
    np.savetxt(name, a, delimiter=",", fmt=f"%.{digits}g")
    print(f"{name:24s} {a.shape[0]:7,d} x {a.shape[1]}")


if __name__ == "__main__":
    x, y = digits()
    save("digits.csv", x)
    save("digits_labels.csv", y[:, None])
    save("digits_scores.csv", PCA(10, svd_solver="full").fit_transform(x), 12)
    save("digits_start.csv", start(x))

    x = signals(60) @ MIXING.T
    w = np.random.default_rng(0).normal(size=(3, 3))
    ica = FastICA(whiten="unit-variance", w_init=w, tol=1e-10).fit(x)
    save("mixture.csv", x, 9)
    save("mixture_start.csv", w)
    save("mixture_sources.csv", ica.transform(x), 9)

    x = np.vstack([clothes("train")[0], clothes("t10k")[0]])
    x = x[np.random.default_rng(0).permutation(len(x))]
    z = PCA(50, random_state=0).fit_transform(x)
    for name, a in (("clothes.f32", x), ("clothes50.f32", z)):
        a.astype("<f4").tofile(name)
        print(f"{name:24s} {a.shape[0]:7,d} x {a.shape[1]}")
