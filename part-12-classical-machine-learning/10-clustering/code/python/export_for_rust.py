"""Write the data and the reference answers that the Rust crates read: the digits and the
penguins with scikit-learn's and SciPy's clusterings, two moons with DBSCAN's, and the points
of timings.py as raw little-endian float64."""

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.cluster import DBSCAN, HDBSCAN, KMeans, kmeans_plusplus
from sklearn.datasets import load_digits, make_moons
from sklearn.mixture import GaussianMixture

from data import Array, penguins, standardize
from hierarchy import LINKAGES
from kmeans import random_start
from timings import blobs, plane


def save(name: str, *columns: Array) -> None:
    np.savetxt(name, np.column_stack(columns), delimiter=",", fmt="%.17g")


if __name__ == "__main__":
    digits, _ = load_digits(return_X_y=True)
    start = random_start(digits, 10, np.random.default_rng(0))
    model = KMeans(10, init=start, n_init=1, tol=0).fit(digits)
    save("digits.csv", digits)
    save("digits_start.csv", start)
    save("digits_labels.csv", model.labels_)
    print(f"digits: cost {model.inertia_:.6f} after {model.n_iter_} rounds")

    _, raw = penguins()
    x = standardize(raw)
    trees = [linkage(x, method) for method in LINKAGES]
    save("penguins_x.csv", x)
    save("penguins_heights.csv", *(tree[:, 2] for tree in trees))
    save("penguins_three.csv", *(fcluster(tree, 3, "maxclust") for tree in trees))
    mixture = GaussianMixture(3, n_init=20, random_state=0).fit(x)
    sizes = np.sort(np.bincount(mixture.predict(x)))
    print(
        f"penguins: mixture log-likelihood {mixture.score(x) * len(x):.4f}, sizes {sizes.tolist()}"
    )

    moons, _ = make_moons(400, noise=0.08, random_state=0)
    dense = DBSCAN(eps=0.15, min_samples=5).fit(moons)
    core = np.zeros(400, dtype=int)
    core[dense.core_sample_indices_] = 1
    stable = HDBSCAN(min_cluster_size=20, copy=True).fit_predict(moons)
    save("moons.csv", moons, dense.labels_, core, stable)
    print(
        f"moons: DBSCAN {dense.labels_.max() + 1} clusters and {np.sum(dense.labels_ < 0)} noise points,",
        end="",
    )
    print(f" HDBSCAN {stable.max() + 1} and {np.sum(stable < 0)}")

    x = blobs(200_000)
    x.astype("<f8").tofile("blobs.f64")
    save("blobs_start.csv", kmeans_plusplus(x, 64, random_state=0)[0])
    for n in (1000, 3000, 10_000, 20_000, 30_000, 100_000, 300_000, 1_000_000):
        plane(n).astype("<f8").tofile(f"plane_{n}.f64")
    print("points of timings.py: blobs.f64 and plane_*.f64")
