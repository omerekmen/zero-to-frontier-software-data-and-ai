"""What the main settings of t-SNE and UMAP do to a map of the digits."""

import warnings

import numpy as np
from sklearn.manifold import TSNE
from umap import UMAP

from data import Array, digits
from maps import distances_kept, recall, trust


def umap(neighbours: int, min_dist: float) -> UMAP:
    return UMAP(
        n_neighbors=neighbours,
        min_dist=min_dist,
        random_state=0,
        n_jobs=1,
        compatibility_layout=False,
    )


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    x = digits()[0].astype(np.float32)

    def line(name: str, z: Array) -> str:
        numbers = recall(x, z), trust(x, z), distances_kept(x, z)
        return f"   {name:38s}" + "".join(f"{v:9.3f}" for v in numbers)

    print(f"{'neighbours, trustworthiness, distances':>68s}")
    for perplexity in (5, 15, 30, 100, 300):
        z = TSNE(perplexity=perplexity, random_state=0).fit_transform(x)
        print(line(f"t-SNE, perplexity {perplexity}", z), flush=True)
    for neighbours in (5, 15, 50, 200):
        z = umap(neighbours, 0.1).fit_transform(x)
        print(line(f"UMAP, {neighbours} neighbours", z), flush=True)
    for min_dist in (0, 0.5, 0.99):
        z = umap(15, min_dist).fit_transform(x)
        print(line(f"UMAP, 15 neighbours, min_dist {min_dist}", z), flush=True)
