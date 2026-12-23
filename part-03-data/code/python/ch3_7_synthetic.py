"""Chapter 3.7, layer 5: synthetic data: train on synthetic, test on real, and check for copies."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import train_test_split  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
M = penguins.select(COLS).to_numpy()
species = penguins["species"].to_numpy()
male = (penguins["sex"] == "MALE").to_numpy()
SPECIES = sorted(set(species))
GROUPS = [(s, x) for s in SPECIES for x in (False, True)]  # species and sex


def features(m: np.ndarray, sp: np.ndarray) -> np.ndarray:
    return np.column_stack([m] + [sp == s for s in SPECIES[1:]])


def synthesize(
    m: np.ndarray,
    sp: np.ndarray,
    y: np.ndarray,
    how: str,
    rng: np.random.Generator,
    n: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """New rows per species and sex group: n each, or as many as the real group has."""
    out_m, out_sp, out_y = [], [], []
    for s, sex in GROUPS:
        g = m[(sp == s) & (y == sex)]
        k = n or len(g)
        if how == "copies":  # real rows drawn again, with replacement
            new = g[rng.integers(0, len(g), k)]
        elif how == "independent columns":  # right means and spreads, no correlations
            new = rng.normal(g.mean(axis=0), g.std(axis=0), size=(k, 4))
        elif how == "species ignored":  # one normal per sex, all species pooled
            pooled = m[y == sex]
            new = rng.multivariate_normal(pooled.mean(axis=0), np.cov(pooled.T), size=k)
        else:  # "correlated normal": the group's means, spreads and correlations
            new = rng.multivariate_normal(g.mean(axis=0), np.cov(g.T), size=k)
        out_m.append(new)
        out_sp += [s] * k
        out_y += [sex] * k
    return np.vstack(out_m), np.array(out_sp), np.array(out_y)


def within_corr(m: np.ndarray, sp: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.stack([np.corrcoef(m[(sp == s) & (y == x)].T) for s, x in GROUPS])


def nearest(a: np.ndarray, b: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """Distance from each row of a to its nearest row of b, in standard deviations."""
    d = ((a[:, None, :] - b[None, :, :]) / scale) ** 2
    return np.sqrt(d.sum(axis=2)).min(axis=1)


model = make_pipeline(StandardScaler(), LogisticRegression())
HOWS = ["real", "copies", "independent columns", "correlated normal", "species ignored"]
acc: dict[str, list[float]] = {h: [] for h in HOWS}
corr_gap: dict[str, list[float]] = {h: [] for h in HOWS[1:]}
closeness: dict[str, list[float]] = {h: [] for h in ["real test rows", *HOWS[1:]]}
small: dict[str, list[float]] = {
    "60 real rows": [],
    "60 real rows + 1,200 synthetic": [],
}
for seed in range(20):
    rng = np.random.default_rng(seed)
    tr, te = train_test_split(
        np.arange(len(male)), test_size=0.3, random_state=seed, stratify=male
    )
    X_test, y_test = features(M[te], species[te]), male[te]
    scale = M[tr].std(axis=0)
    real_corr = within_corr(M[tr], species[tr], male[tr])
    # 1-2. Train on real or synthetic rows, always test on real penguins
    for how in HOWS:
        if how == "real":
            m, sp, y = M[tr], species[tr], male[tr]
        else:
            m, sp, y = synthesize(M[tr], species[tr], male[tr], how, rng)
            corr_gap[how].append(
                float(np.abs(within_corr(m, sp, y) - real_corr).mean())
            )
            closeness[how].append(float(np.median(nearest(m, M[tr], scale))))
        acc[how].append(model.fit(features(m, sp), y).score(X_test, y_test))
    closeness["real test rows"].append(float(np.median(nearest(M[te], M[tr], scale))))
    # 3. A generator fitted on 60 real penguins, against those 60 penguins alone
    few = rng.choice(tr, 60, replace=False)
    small["60 real rows"].append(
        model.fit(features(M[few], species[few]), male[few]).score(X_test, y_test)
    )
    gm, gs, gy = synthesize(
        M[few], species[few], male[few], "correlated normal", rng, n=200
    )
    both = features(np.vstack([M[few], gm]), np.concatenate([species[few], gs]))
    small["60 real rows + 1,200 synthetic"].append(
        model.fit(both, np.concatenate([male[few], gy])).score(X_test, y_test)
    )

print(
    f"1. predicting a penguin's sex, tested on {len(te)} real penguins; mean of 20 splits"
)
print("   trained on            accuracy   gap in within-group correlations")
for how in HOWS:
    gap = f"{np.mean(corr_gap[how]):.3f}" if how in corr_gap else "-"
    print(f"   {how:<21} {np.mean(acc[how]):8.3f}   {gap}")
print(
    "2. median distance to the nearest real training penguin, in standard deviations:"
)
for name, values in closeness.items():
    print(f"   {name:<21} {np.mean(values):.3f}")
print(
    "3. 60 real training penguins, with and without rows from a generator fitted on them:"
)
for name, values in small.items():
    print(f"   {name:<31} accuracy {np.mean(values):.3f}")
