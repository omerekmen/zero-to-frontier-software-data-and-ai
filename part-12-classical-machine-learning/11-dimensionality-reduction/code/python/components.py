"""How many principal components? Six rules on data with five known components, and on real
data, where the rules ask different questions."""

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from sklearn.datasets import load_breast_cancer, load_wine
from sklearn.decomposition import PCA
from sklearn.model_selection import KFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline

from data import Array, digits


def variances(x: Array) -> Array:
    s = np.linalg.svd(x - x.mean(axis=0), compute_uv=False)
    return s[: min(len(x) - 1, x.shape[1])] ** 2 / (len(x) - 1)


def standardized(x: Array) -> Array:
    x = x[:, x.std(axis=0) > 0]
    return (x - x.mean(axis=0)) / x.std(axis=0)


def share(x: Array, target: float = 0.9) -> int:
    """Enough components for 90% of the variance."""
    v = variances(x)
    return int(np.searchsorted(np.cumsum(v) / v.sum(), target)) + 1


def kaiser(x: Array) -> int:
    """Components of the standardized data with more variance than a single feature."""
    return int((variances(standardized(x)) > 1).sum())


def parallel(x: Array, rng: np.random.Generator, copies: int = 50) -> int:
    """Horn (1965): components with more variance than those of data whose columns have been
    shuffled, which keeps every feature and destroys what ties them together."""
    null = [
        variances(np.column_stack([rng.permutation(c) for c in x.T]))
        for _ in range(copies)
    ]
    above = variances(x) > np.percentile(null, 95, axis=0)
    return len(above) if above.all() else int(np.argmin(above))


def threshold(x: Array) -> int:
    """Gavish and Donoho (2014): singular values above a multiple of the median one, the best
    cut for removing noise that is equal in all features."""
    ratio = min(x.shape) / max(x.shape)
    low, high = (1 - np.sqrt(ratio)) ** 2, (1 + np.sqrt(ratio)) ** 2
    root = np.sqrt(ratio**2 + 14 * ratio + 1)
    cut = np.sqrt(2 * (ratio + 1) + 8 * ratio / (ratio + 1 + root))

    def below(m: float) -> float:
        density = quad(lambda t: np.sqrt((high - t) * (t - low)) / t, low, m)[0]
        return density / (2 * np.pi * ratio) - 0.5

    s = np.sqrt(variances(x))
    return int((s > cut / np.sqrt(brentq(below, low, high)) * np.median(s)).sum())


def minka(x: Array) -> int:
    """Minka (2000): the most probable number under probabilistic PCA."""
    return int(PCA("mle", svd_solver="full").fit(x).n_components_)


def held_out(x: Array, largest: int) -> int:
    """The best density for points left out, under probabilistic PCA."""
    folds = KFold(5, shuffle=True, random_state=0)
    model = [PCA(k, svd_solver="full") for k in range(1, largest + 1)]
    return int(np.argmax([cross_val_score(m, x, cv=folds).mean() for m in model])) + 1


def rules(x: Array, rng: np.random.Generator, largest: int) -> dict[str, int]:
    return {
        "90% of the variance": share(x),
        "variance above 1 (Kaiser)": kaiser(x),
        "above shuffled columns (Horn)": parallel(x, rng),
        "above the noise (Gavish-Donoho)": threshold(x),
        "most probable (Minka)": minka(x),
        "density of held-out points": held_out(x, largest),
    }


def known(rng: np.random.Generator, equal: bool) -> Array:
    """300 points, 40 features, 5 components, noise that is equal in all features or not."""
    weights = rng.normal(size=(40, 5)) * [2, 1.5, 1.2, 1, 0.8]
    noise = 2 * rng.normal(size=(300, 40))
    x = rng.normal(size=(300, 5)) @ weights.T
    return x + noise if equal else standardized(x + noise * rng.uniform(0.5, 3, 40))


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print(
        "1. Five components in 40 features, 100 data sets: median, and share of fives"
    )
    print("                                     equal noise     unequal noise")
    results = [
        [rules(known(rng, equal), rng, 12) for _ in range(100)]
        for equal in (True, False)
    ]
    for rule in results[0][0]:
        text = ""
        for runs in results:
            k = np.array([run[rule] for run in runs])
            text += f"   {np.median(k):4.0f}  {(k == 5).mean():5.0%}    "
        print(f"   {rule:32s}{text}")

    print("\n2. Real data: the number that each rule chooses")
    data = {
        "digits": digits()[0],
        "cancer": standardized(load_breast_cancer().data),
        "wine": standardized(load_wine().data),
    }
    data["digits"] = data["digits"][:, data["digits"].std(axis=0) > 0]
    table = {name: rules(x, rng, min(60, x.shape[1] - 1)) for name, x in data.items()}
    sizes = "   ".join(f"{name} ({x.shape[1]})" for name, x in data.items())
    print(f"{'':37s}{sizes}")
    for rule in table["digits"]:
        text = "".join(f"{table[name][rule]:12d}" for name in table)
        print(f"   {rule:32s}{text}")

    print("\n3. The digits: 5 nearest neighbours after PCA, share right in 5 folds")
    x, y = digits()
    folds = KFold(5, shuffle=True, random_state=0)
    for size in (2, 5, 9, 15, 21, 30, 40, 60):
        model = make_pipeline(PCA(size, random_state=0), KNeighborsClassifier(5))
        print(
            f"   {size:2d} components {cross_val_score(model, x, y, cv=folds).mean():.4f}"
        )
    print(
        f"   64 pixels     {cross_val_score(KNeighborsClassifier(5), x, y, cv=folds).mean():.4f}"
    )
