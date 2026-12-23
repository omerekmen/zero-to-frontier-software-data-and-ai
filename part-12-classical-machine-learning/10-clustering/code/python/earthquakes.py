"""Groups by shape and noise: 1,000 earthquakes near Fiji. DBSCAN needs a radius and no number of
clusters; k-means, told to find three groups, cuts the longest zone of earthquakes in two."""

import numpy as np
import pandas as pd
from scipy.spatial import KDTree
from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture

from data import quakes
from density import dbscan

if __name__ == "__main__":
    table, x = quakes()
    print("1. The distance to the 4th nearest other earthquake, km")
    fourth = np.sort(KDTree(x).query(x, 5)[0][:, 4])
    marks = (0.1, 0.5, 0.9, 0.95, 0.99, 1.0)
    print("   share of earthquakes  " + "".join(f"{q:8.0%}" for q in marks))
    print(
        "   at most               "
        + "".join(f"{np.quantile(fourth, q):8.0f}" for q in marks)
    )

    print("\n2. DBSCAN with eps = 250 km, at least 5 earthquakes")
    labels, core = dbscan(x, 250, 5)
    names = ("Tonga arc", "Vanuatu arc", "deep group")
    order = np.argsort(-np.bincount(labels[labels >= 0]))
    zone = np.array(
        [-1 if c < 0 else int(np.flatnonzero(order == c)[0]) for c in labels]
    )
    for c in range(labels.max() + 1):
        there = table[zone == c]
        spans = (
            f"{there[v].min():g} to {there[v].max():g}"
            for v in ("lat", "long", "depth")
        )
        lat, long, depth = spans
        print(
            f"   {names[c]:12s} {len(there):4d}   latitude {lat}, longitude {long}, depth {depth} km"
        )
    print(f"   noise        {np.sum(zone < 0):4d}   core points {core.sum()}")

    print(
        "\n3. The other methods, compared with DBSCAN's zones: adjusted Rand index, and the"
    )
    print("   silhouette of each clustering")
    print("   method              k = 2           k = 3")
    for name in ("k-means", "Gaussian mixture", "Ward", "single linkage"):
        line = f"   {name:16s}"
        for k in (2, 3):
            if name == "k-means":
                found = KMeans(k, n_init=20, random_state=0).fit_predict(x)
                if k == 3:
                    thirds = found
            elif name == "Gaussian mixture":
                found = GaussianMixture(k, n_init=10, random_state=0).fit_predict(
                    x / 100
                )
            else:
                link = name.split()[0].lower()
                found = AgglomerativeClustering(k, linkage=link).fit_predict(x)
            line += f"   {adjusted_rand_score(zone, found):.3f} ({silhouette_score(x, found):.2f})"
        print(line)
    found = HDBSCAN(min_cluster_size=50, copy=True).fit_predict(x)
    print(
        f"   HDBSCAN, clusters of at least 50: {found.max() + 1} clusters, {np.sum(found < 0)} noise,"
        f" {adjusted_rand_score(zone, found):.3f}"
    )
    print(
        f"   the zones of DBSCAN themselves: silhouette {silhouette_score(x, zone):.2f}"
    )

    print("\n4. The three clusters of k-means")
    for c in range(3):
        there = table[thirds == c]
        shares = ", ".join(
            f"{names[z]} {np.sum((thirds == c) & (zone == z))}" for z in range(3)
        )
        south, north = there["lat"].min(), there["lat"].max()
        print(
            f"   {len(there):4d} earthquakes, latitude {south:g} to {north:g}: {shares}"
        )

    chart = pd.DataFrame(
        {
            "long": table["long"],
            "lat": table["lat"],
            "depth": table["depth"],
            "dbscan": zone,
            "kmeans": thirds,
        }
    )
    chart.iloc[::2].to_csv("earthquakes.csv", index=False)
