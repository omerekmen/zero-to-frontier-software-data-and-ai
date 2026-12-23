"""The modules of this chapter against tea-tasting, SciPy, DoubleML, networkx, rdrobust and
linearmodels, on the same data."""

import math
import warnings

import networkx as nx
import numpy as np
import pandas as pd
import tea_tasting as tt
from doubleml import DoubleMLData, DoubleMLIRM
from linearmodels.iv import IV2SLS
from rdrobust import rdrobust
from scipy import stats
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import adjust
import data
from graph import separated
from natural import jump, nudge
from trial import compare, compare_ratio, lottery_check, without_past

warnings.filterwarnings("ignore")
rng = np.random.default_rng(0)
np.random.seed(0)  # for DoubleML

before = data.per_customer("1997-01-01", "1998-01-01")
after = data.per_customer("1998-01-01", "1998-07-01")
number = data.per_customer("1998-01-01", "1998-07-01", None)
treated = rng.permutation(len(after)) < len(after) // 2
table = pd.DataFrame(
    {"user": np.arange(len(after)), "variant": treated.astype(int), "after": after}
)
table["before"], table["orders"] = before, number
result = tt.Experiment(
    plain=tt.Mean("after", use_t=False),
    cuped=tt.Mean("after", covariate="before", use_t=False),
    ratio=tt.RatioOfMeans("after", "orders", use_t=False),
    split=tt.SampleRatio(method="norm", correction=False),
).analyze(table)
ours = {
    "plain": compare(after, treated),
    "cuped": compare(without_past(after, before), treated),
    "ratio": compare_ratio(after, number, treated),
}
print("tea-tasting: effect and p-value, theirs and ours")
for name, effect in ours.items():
    theirs = result[name]
    print(f"  {name}: {theirs.effect_size:.6f} {effect.value:.6f}", end="")
    print(f"   {theirs.pvalue:.6f} {effect.p_value():.6f}")

counts = np.array([21307.0, 21387.0, 21306.0])
print("\nthree groups, chi-squared test:", end="")
print(f" SciPy {stats.chisquare(counts).pvalue:.6f}", end="")
print(f", ours {lottery_check(counts, np.ones(3)):.6f}")

agree = 0
for _ in range(2000):
    names = [f"n{i}" for i in range(7)]
    arrows = [(a, b) for i, a in enumerate(names) for b in names[i + 1 :]]
    chosen = [arrow for arrow in arrows if rng.random() < 0.35]
    graph = {n: {a for a, b in chosen if b == n} for n in names}
    a, b, *rest = rng.permutation(names).tolist()
    fixed = set(rest[: rng.integers(0, 5)])
    net = nx.DiGraph(chosen)
    net.add_nodes_from(names)
    agree += separated(graph, a, b, fixed) == nx.is_d_separator(net, {a}, {b}, fixed)
print(f"\nblocked paths in 2,000 random graphs: networkx agrees {agree} times")

x, quit_, gain = data.smokers()
line, chance = (
    LinearRegression(),
    make_pipeline(StandardScaler(), LogisticRegression(alpha=0)),
)
yes, no, share = adjust.learn(x.to_numpy(), quit_, gain, line, chance)
robust = adjust.doubly_robust(gain, quit_, yes, no, share)
frame = x.assign(gain=gain, quit=quit_.astype(float))
theirs = DoubleMLIRM(
    DoubleMLData(frame, "gain", "quit"), line, chance, n_folds=5, n_rep=20
).fit()
print(f"\nsmokers: DoubleML {theirs.coef[0]:.2f} ({theirs.se[0]:.2f})", end="")
print(f", ours {robust.value:.2f} ({robust.error:.2f})")

votes = data.elections()
shares, now = votes["before"].to_numpy(), votes["now"].to_numpy()
theirs = rdrobust(now, shares, c=0.5, h=0.1, vce="hc1", masspoints="off")
effect = jump(shares, now, 0.5, 0.1)
print(
    f"elections: rdrobust {theirs.coef.iloc[0, 0]:.6f} ({theirs.se.iloc[0, 0]:.6f})",
    end="",
)
print(f", ours {effect.value:.6f} ({effect.error:.6f})")

mails = data.emails()
mails = mails[mails["mail"] != "women"]
pushed = (mails["mail"] == "men").to_numpy()
visit, spend = mails["visit"].to_numpy(float), mails["spend"].to_numpy(float)
ones = pd.DataFrame({"one": np.ones(len(visit))})
theirs = IV2SLS(spend, ones, visit, pushed.astype(float)).fit(cov_type="robust")
effect = nudge(spend, visit, pushed)
print(f"e-mails: linearmodels {theirs.params.iloc[1]:.6f}", end="")
print(
    f" ({theirs.std_errors.iloc[1]:.6f}), ours {effect.value:.6f} ({effect.error:.6f})"
)
assert math.isfinite(effect.error)
