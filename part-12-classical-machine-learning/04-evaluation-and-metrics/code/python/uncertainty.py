"""How sure is a test score? Confidence intervals and paired comparisons.

Part 1: accuracy on 171 held-out breast-cancer tumours, two models; Wald, Wilson and bootstrap
intervals, and McNemar's test for the difference.
Part 2: ROC AUC on 6,057 held-out RAND person-years (rare outcome), two models; DeLong,
Hanley-McNeil and bootstrap standard errors, and DeLong's paired test.
Part 3: how the width of an interval shrinks with the size of the test set.
Part 4: how much the best of K models flatters itself on a shared test set.
Writes rand_test_scores.csv (the Part 2 test labels and both models' scores) and
winners_curse.csv (Part 4).
"""

import numpy as np
import statsmodels.api as sm
from scipy.stats import binomtest, norm, rankdata
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from metrics import auc_rank

Z = float(norm.ppf(0.975))
rng = np.random.default_rng(0)


def wald(k: int, n: int) -> tuple[float, float]:
    p = k / n
    h = Z * np.sqrt(p * (1 - p) / n)
    return p - h, p + h


def wilson(k: int, n: int) -> tuple[float, float]:
    p = k / n
    centre = (p + Z**2 / (2 * n)) / (1 + Z**2 / n)
    h = Z * np.sqrt(p * (1 - p) / n + Z**2 / (4 * n**2)) / (1 + Z**2 / n)
    return centre - h, centre + h


def delong(y: np.ndarray, scores: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """AUCs of several score vectors on the same cases and their covariance (DeLong 1988)."""
    pos, neg = y == 1, y == 0
    m, n = int(pos.sum()), int(neg.sum())
    v10, v01 = [], []
    for s in scores:
        r_all = rankdata(s)
        # for each positive, the share of negatives it beats; for each negative,
        # the share of positives above it
        v10.append((r_all[pos] - rankdata(s[pos])) / n)
        v01.append(1 - (r_all[neg] - rankdata(s[neg])) / m)
    a10, a01 = np.array(v10), np.array(v01)
    aucs = a10.mean(axis=1)
    cov = np.atleast_2d(np.cov(a10)) / m + np.atleast_2d(np.cov(a01)) / n
    return aucs, cov


def hanley_mcneil(auc: float, m: int, n: int) -> float:
    q1, q2 = auc / (2 - auc), 2 * auc**2 / (1 + auc)
    var = (auc * (1 - auc) + (m - 1) * (q1 - auc**2) + (n - 1) * (q2 - auc**2)) / (
        m * n
    )
    return float(np.sqrt(var))


# Part 1: accuracy, breast cancer, 30 features against 3
X, target = load_breast_cancer(return_X_y=True)
y = (target == 0).astype(int)
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=0
)
three = [0, 1, 7]  # mean radius, mean texture, mean concave points
correct = {}
for name, cols in (("A: 30 features", list(range(30))), ("B: 3 features", three)):
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(
        X_tr[:, cols], y_tr
    )
    correct[name] = model.predict(X_te[:, cols]) == y_te
n_te = len(y_te)
print(f"Part 1: {n_te} test tumours")
print("model            accuracy   Wald 95%          Wilson 95%        bootstrap 95%")
boot_idx = rng.integers(0, n_te, size=(10_000, n_te))
for name, c in correct.items():
    k = int(c.sum())
    lo_w, hi_w = wald(k, n_te)
    lo_s, hi_s = wilson(k, n_te)
    lo_b, hi_b = np.quantile(c[boot_idx].mean(axis=1), [0.025, 0.975])
    print(
        f"{name:15s} {k / n_te:8.4f}   [{lo_w:.4f}, {hi_w:.4f}]  [{lo_s:.4f}, {hi_s:.4f}]"
        f"  [{lo_b:.4f}, {hi_b:.4f}]"
    )
a, b = correct["A: 30 features"], correct["B: 3 features"]
only_a, only_b = int(np.sum(a & ~b)), int(np.sum(~a & b))
p_mcnemar = binomtest(only_a, only_a + only_b, 0.5).pvalue
diff_boot = a[boot_idx].mean(axis=1) - b[boot_idx].mean(axis=1)
lo_d, hi_d = np.quantile(diff_boot, [0.025, 0.975])
print(
    f"difference A - B: {a.mean() - b.mean():.4f}, paired bootstrap 95% [{lo_d:.4f}, {hi_d:.4f}]"
)
print(
    f"McNemar: A right and B wrong {only_a}, B right and A wrong {only_b}; exact p = {p_mcnemar:.3f}"
)

# Part 2: ROC AUC, RAND 10+ visits, all nine features against the four insurance features
df = sm.datasets.randhie.load_pandas().data
yr = (df["mdvis"] >= 10).to_numpy(dtype=int)
Xr = df.drop(columns="mdvis")
Xr_tr, Xr_te, yr_tr, yr_te = train_test_split(
    Xr, yr, test_size=0.3, stratify=yr, random_state=0
)
insurance = ["lncoins", "idp", "lpi", "fmde"]
scores = []
feature_sets: list[list[str]] = [list(Xr.columns), insurance]
for features in feature_sets:
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(
        Xr_tr[features], yr_tr
    )
    scores.append(model.predict_proba(Xr_te[features])[:, 1])
m, n = int(yr_te.sum()), int(len(yr_te) - yr_te.sum())
with open("rand_test_scores.csv", "w") as f:  # read by the Rust crates
    f.write("y,score_a,score_b\n")
    f.writelines(f"{t},{a:.17g},{b:.17g}\n" for t, a, b in zip(yr_te, *scores))
aucs, cov = delong(yr_te, scores)
boot = rng.integers(0, len(yr_te), size=(2000, len(yr_te)))
boot_aucs = np.array([[auc_rank(yr_te[i], s[i]) for s in scores] for i in boot])
print(f"\nPart 2: {len(yr_te)} test person-years, {m} positive")
print(
    "model                ROC AUC   s.e. DeLong   Hanley-McNeil   bootstrap   DeLong 95%"
)
for j, name in enumerate(("A: all nine features", "B: insurance only")):
    se = float(np.sqrt(cov[j, j]))
    print(
        f"{name:20s} {aucs[j]:8.4f} {se:11.4f} {hanley_mcneil(aucs[j], m, n):14.4f}"
        f" {boot_aucs[:, j].std(ddof=1):11.4f}   [{aucs[j] - Z * se:.4f}, {aucs[j] + Z * se:.4f}]"
    )
d = aucs[0] - aucs[1]
se_paired = float(np.sqrt(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]))
se_unpaired = float(np.sqrt(cov[0, 0] + cov[1, 1]))
corr = cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])
print(f"difference A - B {d:.4f}; correlation of the two AUC estimates {corr:.3f}")
print(
    f"paired s.e. {se_paired:.4f} (z = {d / se_paired:.2f}, p = {2 * norm.sf(abs(d / se_paired)):.2g});"
    f" ignoring the pairing {se_unpaired:.4f} (z = {d / se_unpaired:.2f})"
)
print(
    f"paired bootstrap s.e. of the difference {np.std(boot_aucs[:, 0] - boot_aucs[:, 1], ddof=1):.4f}"
)

# Part 3: interval width against test-set size
print("\nPart 3: 95% half-width of an accuracy near 0.90, by test-set size")
for size in (100, 500, 1000, 5000, 10_000, 100_000):
    print(f"  n = {size:7,d}: +/- {Z * np.sqrt(0.9 * 0.1 / size):.4f}")
need = int(np.ceil((Z / 0.01) ** 2 * 0.9 * 0.1))
print(f"half-width 0.01 needs n = {need:,} (normal approximation at 0.90)")
hoeffding = int(np.ceil(np.log(2 / 0.05) / (2 * 0.01**2)))
print(f"half-width 0.01 for any accuracy, Hoeffding's bound: n = {hoeffding:,}")

# Part 4: the winner's curse. K models with the same true accuracy, 0.90, and independent
# errors are scored on one test set; the best observed score overstates the truth.
print("\nPart 4: best of K equally good models (true accuracy 0.90), 2,000 repetitions")
print("and the normal approximation sigma * E[max of K standard normals]")
print("     K   E[max]   n = 500: simulated  approx   n = 5,000: simulated  approx")
ks = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
grid_z = np.linspace(-8, 8, 16_001)
rows = []
for k in ks:
    # E[max] = integral of z * K * phi(z) * Phi(z)^(K-1)
    e_max = float(
        np.trapezoid(
            grid_z * k * norm.pdf(grid_z) * norm.cdf(grid_z) ** (k - 1), grid_z
        )
    )
    gains, approx = [], []
    for size in (500, 5000):
        best = rng.binomial(size, 0.9, size=(2000, k)).max(axis=1) / size
        # rounded to five decimals; adding 0.0 turns a rounded -0.0 into 0.0
        gains.append(round(float(best.mean() - 0.9), 5) + 0.0)
        approx.append(e_max * np.sqrt(0.9 * 0.1 / size))
    rows.append((k, *gains))
    print(
        f"{k:6d} {e_max:8.4f} {gains[0]:19.4f} {approx[0]:7.4f}"
        f" {gains[1]:21.4f} {approx[1]:7.4f}"
    )
with open("winners_curse.csv", "w") as f:
    f.write("models,optimism_n500,optimism_n5000\n")
    f.writelines(f"{k},{g500:.5f},{g5000:.5f}\n" for k, g500, g5000 in rows)
