"""The detectors of this chapter against scikit-learn, SciPy and PyOD."""

import numpy as np
from pyod.models.ecod import ECOD
from scipy.stats import false_discovery_control, genpareto, spearmanr
from sklearn.covariance import MinCovDet
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.svm import OneClassSVM

import data
import few
import forest
import neighbours
import oneclass
import tails
import thresholds
from robust import densest_half, mahalanobis, robust_covariance

x = np.log10(data.animals().to_numpy())
library = MinCovDet(random_state=0).fit(x)
ours, theirs = mahalanobis(x, *robust_covariance(x)), library.mahalanobis(x)
halves = [
    np.linalg.det(np.cov(x[h].T)) for h in (densest_half(x), library.raw_support_)
]
print(
    f"robust covariance: rank correlation {spearmanr(ours, theirs)[0]:.3f}; determinant"
)
print(f"  of the densest half {halves[0]:.5f}, library {halves[1]:.5f}")

rng = np.random.default_rng(1)
z = rng.standard_t(3, size=(2000, 5))
nearest = NearestNeighbors(n_neighbors=6).fit(z).kneighbors(z)[0][:, 5]
lof = -LocalOutlierFactor(n_neighbors=20).fit(z).negative_outlier_factor_
print("largest difference")
print(
    f"  5th neighbour        {np.abs(neighbours.distance(z, z, 6) - nearest).max():.1e}"
)
print(
    f"  local outlier factor {np.abs(neighbours.local_outlier_factor(z) - lof).max():.1e}"
)
machine = OneClassSVM(nu=0.1, gamma=0.2, tol=1e-6).fit(z)
border = oneclass.fit(z, nu=0.1, gamma=0.2)
gap = np.abs(border.score(z) + machine.decision_function(z) / (0.1 * len(z))).max()
print(f"  one-class machine    {gap:.1e} of {border.level:.3f}")
p = thresholds.p_values(rng.normal(size=500), rng.normal(1, 1, size=300))
adjusted = false_discovery_control(p) <= 0.2
print(f"  alarms               {(thresholds.alarms(p, 0.2) != adjusted).sum()}")

excess = genpareto.rvs(0.2, scale=2, size=100_000, random_state=2)
print("\nshape 0.2 and scale 2 of a Pareto distribution from 100,000 values: ", end="")
print("{:.3f} and {:.3f}".format(*thresholds.pareto(excess)))

print("\nAUC on three tables      forest  sklearn     tails     ECOD   8 rows")
for name in ("6_cardio", "32_shuttle", "38_thyroid"):
    x, strange = data.table(name)
    z = data.standardize(x)
    scores = (
        forest.score(x, x),
        -IsolationForest(random_state=0).fit(x).score_samples(x),
        tails.score(x, x),
        ECOD().fit(x).decision_scores_,
        few.score(z, z),
    )
    values = "".join(f"{roc_auc_score(strange, score):9.4f}" for score in scores)
    print(f"  {name:20}{values}")
