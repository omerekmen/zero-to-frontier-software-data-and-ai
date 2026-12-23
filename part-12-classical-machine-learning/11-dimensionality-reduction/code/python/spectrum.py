"""From t-SNE to Laplacian eigenmaps by one number: how much stronger the attraction is than in
t-SNE (Böhm, Berens and Kobak, 2022). UMAP lies in between. On the digits."""

import warnings

import numpy as np
from openTSNE import TSNE
from scipy.spatial.distance import pdist
from scipy.stats import spearmanr
from sklearn.manifold import SpectralEmbedding
from sklearn.metrics import silhouette_score
from umap import UMAP

from data import Array, digits
from maps import recall, trust

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    x, y = digits()
    eigenmap = SpectralEmbedding(2, n_neighbors=15, random_state=0).fit_transform(x)

    def line(name: str, z: Array) -> str:
        same = spearmanr(pdist(z), pdist(eigenmap)).statistic
        return (
            f"   {name:24s} {recall(x, z):.3f}   {trust(x, z):.3f}   "
            f"{silhouette_score(z, y):.3f}   {same:.3f}"
        )

    print(
        "neighbours kept, trustworthiness, silhouette of the digits, and rank correlation"
    )
    print("of the distances on the map with those of the Laplacian eigenmap")
    for strength in (1, 2, 4, 8, 16, 32):
        model = TSNE(exaggeration=strength, random_state=0, n_jobs=2)
        print(line(f"t-SNE, attraction x {strength}", np.asarray(model.fit(x))))
    for name, old in (("UMAP, 0.5 pipeline", True), ("UMAP, 0.6 pipeline", False)):
        model = UMAP(random_state=0, n_jobs=1, compatibility_layout=old)
        print(line(name, model.fit_transform(x)))
    print(line("Laplacian eigenmap", eigenmap))
