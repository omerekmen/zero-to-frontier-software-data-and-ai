"""Old attacks and new ones. Boosted trees learn from labelled attacks on a computer network;
detectors see normal connections only. Every threshold allows 1% false alarms."""

import numpy as np
import xgboost as xgb
from sklearn.ensemble import IsolationForest

import data
from detectors import DETECTORS

type Array = np.ndarray

table, _names, family = data.connections()
x = table.to_numpy()
rng = np.random.default_rng(0)
normal = rng.permutation(np.flatnonzero(family == "normal"))
fit, calibrate, test = np.split(normal, [30_000, 50_000])


def z(rows: Array) -> Array:
    return np.clip(data.standardize(x[rows], x[fit]), -10, 10)


def boosting(attacks: Array) -> xgb.Booster:
    rows, label = np.r_[fit, attacks], np.repeat([0, 1], [len(fit), len(attacks)])
    settings = {
        "objective": "binary:logistic",
        "max_depth": 6,
        "eta": 0.3,
        "nthread": 2,
    }
    return xgb.train(settings, xgb.DMatrix(x[rows], label), 60)


def found(calibration: Array, normal: Array, attack: Array) -> tuple[float, float]:
    """The share of the attacks and of new normal connections above the threshold."""
    level = np.quantile(calibration, 0.99)
    return float((attack > level).mean()), float((normal > level).mean())


print(
    f"{len(x):,} connections, {len(normal):,} normal; {len(fit):,} of them for training"
)
print(
    "found at 1% false alarms (and the share of false alarms on new normal connections)"
)
detectors = ("isolation forest", "5th neighbour", "8 random rows")
heads = ("family", "attacks", *detectors, "trees, family new", "trees, family known")
print("".join(f"{head:>{8 if i < 2 else 20}}" for i, head in enumerate(heads)))
known_normal = z(fit)
results = {}
for name in detectors:
    score = DETECTORS[name]
    s = score(
        known_normal, z(np.r_[calibrate, test, np.flatnonzero(family != "normal")])
    )
    results[name] = np.split(s, [len(calibrate), len(calibrate) + len(test)])
for kind in data.FAMILIES:
    target = np.flatnonzero(family == kind)
    others = np.flatnonzero((family != kind) & (family != "normal"))
    half = rng.random(len(target)) < 0.5
    line = [
        found(old, new, attack[family[family != "normal"] == kind])
        for old, new, attack in results.values()
    ]
    for attacks, rest in (
        (others, target),
        (np.r_[others, target[half]], target[~half]),
    ):
        model = boosting(attacks)
        parts = [
            model.predict(xgb.DMatrix(x[rows]), output_margin=True)
            for rows in (calibrate, test, rest)
        ]
        line.append(found(*parts))
    cells = "".join(f"{f'{hit:.1%} ({false:.1%})':>20}" for hit, false in line)
    print(f"{kind:>8}{len(target):8,}{cells}")
print("\nthe isolation forest with five other seeds, smallest and largest share found")
for kind in data.FAMILIES:
    target = np.flatnonzero(family == kind)
    shares = []
    for seed in range(1, 6):
        forest = IsolationForest(n_estimators=300, random_state=seed).fit(known_normal)
        level = np.quantile(-forest.score_samples(z(calibrate)), 0.99)
        shares.append((-forest.score_samples(z(target)) > level).mean())
    print(f"{kind:>8} {min(shares):.1%} to {max(shares):.1%}")
