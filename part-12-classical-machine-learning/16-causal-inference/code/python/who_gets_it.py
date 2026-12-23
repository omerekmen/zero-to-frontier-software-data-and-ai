"""For whom does the e-mail about women's clothes work? Uplift models learn on one half of the
customers and are judged on the other half, ten times."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

import data
from trial import compare
from uplift import crossed, curve, qini, two_models

ROUNDS = 10
rows = data.emails()
columns = data.email_columns(rows).to_numpy()
kinds = rows["bought"].to_numpy()

print("extra visits per 100 customers, by what they had bought before")
for mail in ("women", "men"):
    print(f"  mail for {mail:6}", end="")
    for kind in ("women's", "men's", "both"):
        part = rows[(rows["bought"] == kind) & rows["mail"].isin([mail, "none"])]
        e = compare(part["visit"].to_numpy(float), (part["mail"] == mail).to_numpy())
        print(f"  {kind}: {100 * e.value:5.1f} ± {196 * e.error:.1f}", end="")
    print()

trees = HistGradientBoostingRegressor(
    max_iter=60,
    learning_rate=0.05,
    max_leaf_nodes=8,
    min_samples_leaf=100,
    random_state=0,
)
curves: dict[str, np.ndarray] = {}
for mail, target in (("women", "visit"), ("men", "visit"), ("women", "spend")):
    use = rows["mail"].isin([mail, "none"]).to_numpy()
    x, what, y = columns[use], kinds[use], rows[target].to_numpy(float)[use]
    treated = (rows["mail"] == mail).to_numpy()[use]
    areas: dict[str, list[float]] = {}
    for r in range(ROUNDS):
        rng = np.random.default_rng(r)
        a = rng.random(len(y)) < 0.5
        b = ~a
        table = {
            k: compare(y[a & (what == k)], treated[a & (what == k)]).value
            for k in set(what)
        }
        scores = {
            "two linear models": two_models(x[a], treated[a], y[a], LinearRegression())(
                x[b]
            ),
            "two boosted models": two_models(x[a], treated[a], y[a], trees)(x[b]),
            "crossed (X-learner)": crossed(x[a], treated[a], y[a], trees)(x[b]),
            "table with 3 lines": np.array([table[k] for k in what[b]]),
            "who visits anyway": trees.fit(x[a], y[a]).predict(x[b]),
            "random numbers": rng.random(b.sum()),
        }
        for name, score in scores.items():
            score = score + 1e-9 * rng.random(
                len(score)
            )  # equal scores in random order
            areas.setdefault(name, []).append(1000 * qini(score, treated[b], y[b]))
            if (mail, target) == ("women", "visit"):
                gain = curve(score, treated[b], y[b])
                grid = np.linspace(0, 1, 41)
                steps = np.concatenate([[0], gain])
                sample = 1000 * np.interp(grid, np.linspace(0, 1, len(steps)), steps)
                curves[name] = curves.get(name, np.zeros(41)) + sample / ROUNDS
    unit = "visits" if target == "visit" else "dollars"
    print(f"\n{mail}'s mail, {target}: area above random, {unit} per 1,000 customers")
    for name, values in areas.items():
        print(f"  {name:20}{np.mean(values):8.1f} ± {np.std(values):.1f}")
gains = pd.DataFrame(curves, index=np.linspace(0, 1, 41).round(3)).round(2)
rows = (
    gains.rename_axis("share")
    .reset_index()
    .melt("share", var_name="first", value_name="visits")
)
rows.to_csv("uplift.csv", index=False)
print(
    "\nwomen's mail for the best half of the customers brings this share of all extra visits"
)
print((gains.loc[0.5] / gains.loc[1.0]).round(2).to_string())
