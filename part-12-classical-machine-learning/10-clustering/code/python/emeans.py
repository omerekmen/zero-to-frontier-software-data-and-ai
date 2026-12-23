"""e-means (Bessa et al., 2026), the mini-batch k-means of FAISS, against Lloyd's algorithm on
the 200,000 points of timings.py: passes over the data, seconds, and the final cost."""

import time

import numpy as np
from faiss.contrib.e_means import NumpyEmeans
from sklearn.cluster import KMeans
from sklearn.metrics import pairwise_distances_argmin_min

from data import Array
from timings import blobs


def cost(x: Array, centres: Array) -> float:
    """The k-means cost with every point at its nearest centre."""
    return float((pairwise_distances_argmin_min(x, centres)[1] ** 2).sum())


if __name__ == "__main__":
    x, seeds = blobs(200_000), range(5)
    single = x.astype(np.float32)
    print(
        f"{len(x):,} points, {x.shape[1]} features, {len(seeds)} seeds: mean passes, range of seconds,"
    )
    print("range of the cost relative to the best cost found")
    for k in (64, 1000):
        rows = []
        for name in (
            "Lloyd, to the end",
            "Lloyd, at most 5 rounds",
            "e-means, 5 passes",
        ):
            passes, seconds, costs = [], [], []
            for seed in seeds:
                start = time.perf_counter()
                if name.startswith("Lloyd"):
                    limit = 5 if "5" in name else 300
                    model = KMeans(k, n_init=1, max_iter=limit, random_state=seed).fit(
                        x
                    )
                    centres, rounds = model.cluster_centers_, model.n_iter_
                else:
                    centres, _ = NumpyEmeans(16, k, nepochs=5, seed=seed).train(single)
                    rounds = 5
                seconds.append(time.perf_counter() - start)
                passes.append(rounds)
                costs.append(cost(x, centres.astype(float)))
            rows.append((name, np.mean(passes), seconds, costs))
        best = min(min(costs) for *_, costs in rows)
        for name, rounds, seconds, costs in rows:
            print(
                f"   k = {k:4d}   {name:25s}{rounds:6.1f}   {min(seconds):6.2f} to {max(seconds):5.2f} s"
                f"   {min(costs) / best:.4f} to {max(costs) / best:.4f}"
            )
