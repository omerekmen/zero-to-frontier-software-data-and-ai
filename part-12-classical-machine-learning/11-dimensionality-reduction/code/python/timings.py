"""Seconds: PCA solvers, map makers as the data grow, and new points. The data are the pictures
of clothes; the maps start from their first 50 principal components, as is usual."""

import time
import warnings
from collections.abc import Callable
from typing import Any

import numpy as np
from openTSNE import TSNE as FastTSNE
from pacmap import PaCMAP
from sklearn.decomposition import PCA, IncrementalPCA
from sklearn.manifold import TSNE
from umap import UMAP

from data import clothes

MAPS: dict[str, tuple[int, Callable[[], Any]]] = {
    "t-SNE, scikit-learn": (10_000, lambda: TSNE(n_jobs=2)),
    "t-SNE, openTSNE": (70_000, lambda: FastTSNE(n_jobs=2)),
    "UMAP, 0.5": (70_000, lambda: UMAP(n_jobs=2, compatibility_layout=True)),
    "UMAP, 0.6": (70_000, lambda: UMAP(n_jobs=2, compatibility_layout=False)),
    "PaCMAP": (70_000, lambda: PaCMAP()),
}
SIZES = (1_000, 3_000, 10_000, 30_000, 70_000)


def clock(f: Callable[..., Any], *args: Any) -> tuple[Any, float]:
    """The result, and the seconds it took."""
    t = time.perf_counter()
    result = f(*args)
    return result, time.perf_counter() - t


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    x = np.vstack([clothes("train")[0], clothes("t10k")[0]])
    x = x[np.random.default_rng(0).permutation(len(x))]

    print("PCA to 50 components of 70,000 x 784")
    for solver in ("covariance_eigh", "randomized", "arpack", "full"):
        model, t = clock(PCA(50, svd_solver=solver, random_state=0).fit, x)
        kept = model.explained_variance_ratio_.sum()
        print(f"time pca {solver:16s} {t:.2f} s   variance kept {kept:.5f}")
    model, t = clock(IncrementalPCA(50, batch_size=2_000).fit, x)
    kept = model.explained_variance_ratio_.sum()
    print(f"time pca {'in batches':16s} {t:.2f} s   variance kept {kept:.5f}")

    print("\nPCA to 50 components of 2,000 x 20,000, rank 50 and noise")
    rng = np.random.default_rng(0)
    wide = rng.normal(size=(2_000, 50)) @ rng.normal(size=(50, 20_000))
    wide = (wide + rng.normal(size=wide.shape)).astype(np.float32)
    for solver in ("randomized", "arpack", "full"):
        model, t = clock(PCA(50, svd_solver=solver, random_state=0).fit, wide)
        kept = model.explained_variance_ratio_.sum()
        print(f"time wide {solver:15s} {t:.2f} s   variance kept {kept:.5f}")

    pca = PCA(50, random_state=0).fit(x)
    z = pca.transform(x)
    print("\nMaps, from 50 principal components")
    for name, (_, make) in MAPS.items():
        make().fit(z[:5_000] if name.startswith("UMAP") else z[:500])  # compiles
    fitted = {}
    for n in SIZES:
        for name, (largest, make) in MAPS.items():
            if n <= largest:
                fitted[name], t = clock(make().fit, z[:n])
                print(f"time map {name:20s} {n:6d}   {t:.2f} s", flush=True)

    print("\nA place for 10,000 pictures on the maps of 70,000")
    fitted["UMAP, 0.6"].transform(z[:100])
    print(f"time new PCA, 784 to 50   {clock(pca.transform, x[:10_000])[1]:.3f} s")
    for name in ("UMAP, 0.6", "UMAP, 0.5", "t-SNE, openTSNE"):
        t = clock(fitted[name].transform, z[:10_000])[1]
        print(f"time new {name:16s} {t:.2f} s")
