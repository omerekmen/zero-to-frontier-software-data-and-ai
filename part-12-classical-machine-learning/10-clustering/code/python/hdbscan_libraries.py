"""Three implementations of HDBSCAN on the same points: scikit-learn, hdbscan and fast_hdbscan.
Needs `pip install hdbscan fast_hdbscan`; hdbscan 0.8.44 has no build for Python 3.15 yet, so
this one script runs with Python 3.14."""

import hdbscan
from fast_hdbscan import HDBSCAN as FastHDBSCAN
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score

from timings import clock, plane

# In scikit-learn min_samples counts the point itself, in the other two it does not.
MODELS = {
    "scikit-learn": lambda: HDBSCAN(min_cluster_size=50, min_samples=50, copy=True),
    "hdbscan, default tree": lambda: hdbscan.HDBSCAN(
        min_cluster_size=50, min_samples=49
    ),
    "hdbscan, exact tree": lambda: hdbscan.HDBSCAN(
        min_cluster_size=50, min_samples=49, approx_min_span_tree=False
    ),
    "fast_hdbscan": lambda: FastHDBSCAN(min_cluster_size=50, min_samples=49),
}

if __name__ == "__main__":
    print(
        f"first call of fast_hdbscan, which compiles: {clock(MODELS['fast_hdbscan']().fit, plane(1000)):.1f} s"
    )
    print(
        "                              points   seconds   clusters    noise   ARI with scikit-learn"
    )
    for n in (30_000, 100_000):
        x = plane(n)
        for name, make in MODELS.items():
            if name == "scikit-learn" and n > 30_000:
                continue  # about a minute: see timings.py
            model = make()
            seconds = clock(model.fit, x)
            if name == "scikit-learn":
                reference = model.labels_
            same = (
                f"{adjusted_rand_score(reference, model.labels_):8.3f}"
                if n == 30_000
                else ""
            )
            print(
                f"time {name:22s} {n:9d} {seconds:9.3f} s {model.labels_.max() + 1:9d}"
                f" {(model.labels_ < 0).sum():8d}   {same}",
                flush=True,
            )
