"""Exact and approximate neighbour search at scale, on one thread: brute force against
k-d and ball trees as the dimension grows, and an inverted-file index (IVF) that trades
recall for speed."""

import time
from collections.abc import Callable
from functools import partial
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.cluster import KMeans
from sklearn.neighbors import NearestNeighbors
from threadpoolctl import threadpool_limits

Array = NDArray[np.float64]
Index = NDArray[np.intp]
N, Q, K = 100_000, 1_000, 10


def best_of(f: Callable[[], Any], repeat: int = 3) -> tuple[float, Any]:
    """Fastest of `repeat` calls in milliseconds, and the last call's result."""
    times, out = [], None
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - t0)
    return 1000 * min(times), out


def exact(points: Array, queries: Array, algorithm: str) -> tuple[float, float, Index]:
    nn = NearestNeighbors(n_neighbors=K, algorithm=algorithm, leaf_size=30, n_jobs=1)
    build, _ = best_of(lambda: nn.fit(points))
    query, (_, idx) = best_of(lambda: nn.kneighbors(queries))
    return build, query, idx


class IVF:
    """Inverted file: k-means cells; a query scans only the points of its nprobe nearest cells."""

    def __init__(self, points: Array, nlist: int) -> None:
        km = KMeans(n_clusters=nlist, n_init=1, max_iter=20, random_state=0).fit(points)
        self.centres = km.cluster_centers_
        order = np.argsort(km.labels_, kind="stable")
        bounds = np.searchsorted(km.labels_[order], np.arange(nlist + 1))
        self.cells = [order[bounds[c] : bounds[c + 1]] for c in range(nlist)]
        self.points, self.sq = points, (points**2).sum(axis=1)

    def probe(self, queries: Array, nprobe: int) -> Index:
        cd = (queries**2).sum(1)[:, None] - 2 * queries @ self.centres.T
        cd += (self.centres**2).sum(1)[None, :]
        return np.argpartition(cd, nprobe - 1, axis=1)[:, :nprobe]

    def search(self, queries: Array, nprobe: int) -> Index:
        probes = self.probe(queries, nprobe)
        q = len(queries)
        cand_d = np.full((q, nprobe * K), np.inf)  # K best per probed cell, per query
        cand_i = np.full((q, nprobe * K), -1, dtype=np.intp)
        for slot in range(nprobe):
            col = probes[:, slot]
            for c in np.unique(col):
                qi = np.flatnonzero(col == c)
                members = self.cells[c]
                d = self.sq[members][None, :] - 2 * queries[qi] @ self.points[members].T
                kk = min(K, len(members))
                top = np.argpartition(d, kk - 1, axis=1)[:, :kk]
                cols = slice(slot * K, slot * K + kk)
                cand_d[qi, cols] = np.take_along_axis(d, top, axis=1)
                cand_i[qi, cols] = members[top]
        best = np.argpartition(cand_d, K - 1, axis=1)[:, :K]
        return np.take_along_axis(cand_i, best, axis=1)


with threadpool_limits(limits=1):
    rng = np.random.default_rng(0)
    print(
        f"1. Exact {K}-NN search: {N:,} points, {Q:,} queries, milliseconds, best of 3"
    )
    print("   uniform points in [0, 1]^d")
    print("       d   brute query   k-d build   k-d query   ball build   ball query")
    for d in (2, 4, 8, 16, 32, 64):
        pts, qs = rng.random((N, d)), rng.random((Q, d))
        _, t_brute, ref = exact(pts, qs, "brute")
        b_kd, t_kd, idx_kd = exact(pts, qs, "kd_tree")
        b_ball, t_ball, idx_ball = exact(pts, qs, "ball_tree")
        assert (np.sort(idx_kd, 1) == np.sort(ref, 1)).all()
        assert (np.sort(idx_ball, 1) == np.sort(ref, 1)).all()
        print(
            f"   {d:5}  {t_brute:11.1f}  {b_kd:10.1f}  {t_kd:10.1f}  {b_ball:11.1f}  {t_ball:11.1f}"
        )

    print("   points on a random 4-dimensional plane inside 64 dimensions")
    basis = np.linalg.qr(rng.normal(size=(64, 4)))[0].T  # 4 orthonormal rows
    pts, qs = rng.random((N, 4)) @ basis, rng.random((Q, 4)) @ basis
    _, t_brute, ref = exact(pts, qs, "brute")
    b_kd, t_kd, idx_kd = exact(pts, qs, "kd_tree")
    b_ball, t_ball, idx_ball = exact(pts, qs, "ball_tree")
    assert (np.sort(idx_kd, 1) == np.sort(ref, 1)).all()
    print(
        f"   {64:5}  {t_brute:11.1f}  {b_kd:10.1f}  {t_kd:10.1f}  {b_ball:11.1f}  {t_ball:11.1f}"
    )

    print(
        f"\n2. Approximate search with an inverted file: {N:,} points in 32-D, 100 clusters"
    )
    centres = rng.normal(scale=3.0, size=(100, 32))
    pts = centres[rng.integers(0, 100, N)] + rng.normal(size=(N, 32))
    qs = centres[rng.integers(0, 100, Q)] + rng.normal(size=(Q, 32))
    _, t_brute, truth = exact(pts, qs, "brute")
    t0 = time.perf_counter()
    ivf = IVF(pts, nlist=316)  # about sqrt(N) cells
    build = 1000 * (time.perf_counter() - t0)
    sizes = np.array([len(c) for c in ivf.cells])
    print(
        f"   brute-force query {t_brute:.1f} ms; k-means index, 316 cells, built in {build:.0f} ms"
    )
    print("   nprobe   points scanned   recall@10   query ms   speed-up")
    for nprobe in (1, 2, 4, 8, 16):
        t, found = best_of(partial(ivf.search, qs, nprobe))
        recall = np.mean([len(set(found[i]) & set(truth[i])) / K for i in range(Q)])
        scanned = sizes[ivf.probe(qs, nprobe)].sum(axis=1).mean()
        print(
            f"   {nprobe:6}   {scanned:14,.0f}   {recall:9.3f}   {t:8.1f}   {t_brute / t:8.1f}"
        )
