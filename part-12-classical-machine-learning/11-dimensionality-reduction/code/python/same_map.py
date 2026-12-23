"""The same map from groups that differ and from groups that hardly do: t-SNE cannot see a
constant that is added to all squared distances (Bergam, Snoeck and Verma, 2025). Here every
digit gets a private feature of its own, which adds the same amount to every distance."""

import numpy as np
from scipy.spatial import procrustes
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score
from umap import UMAP

from data import Array, digits
from pca import squared_distances
from tsne import affinities


def with_private_features(x: Array, c: float) -> Array:
    """One more feature for every point, 0 for all others: all squared distances grow by c."""
    return np.hstack([x, np.sqrt(c / 2) * np.eye(len(x))])


if __name__ == "__main__":
    x, y = digits()
    p = affinities(squared_distances(x, x), 30)
    first: dict[str, Array] = {}
    print("The digits, and the digits with a constant added to all squared distances")
    for c in (0, 1_000, 10_000):
        a = with_private_features(x, c)
        d = np.sqrt(squared_distances(a, a)[np.triu_indices(len(a), 1)])
        gap = np.abs(affinities(squared_distances(a, a), 30) - p).max()
        print(f"\nconstant {c:,}")
        print(f"   distances from {d.min():.1f} to {d.max():.1f}")
        print(f"   largest change of a probability of t-SNE  {gap:.1e}")
        print(
            f"   silhouette of the digits in the data      {silhouette_score(a, y):.3f}"
        )
        pca = PCA(2, random_state=0).fit(a)
        maps = {
            "PCA": pca.transform(a),
            "t-SNE": TSNE(random_state=0).fit_transform(a),
            "UMAP": UMAP(
                random_state=0, n_jobs=1, compatibility_layout=False
            ).fit_transform(a),
        }
        for name, z in maps.items():
            gap = procrustes(first.setdefault(name, z), z)[2]
            print(
                f"   {name:6s} silhouette on the map {silhouette_score(z, y):.3f},"
                f" difference from the first map {gap:.4f}"
            )
        print(
            f"   variance that PCA reports to keep: {pca.explained_variance_ratio_.sum():.1%}"
        )
