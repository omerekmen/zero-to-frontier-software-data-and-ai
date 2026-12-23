"""Which customer should get which e-mail? Rules are learned on one half of the experiment and
judged on the other: a rule is worth what happened to those who by chance got what it wants."""

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

import data

ROUNDS = 20
rows = data.emails()
x, y = data.email_columns(rows).to_numpy(), rows["visit"].to_numpy(float)
mail, kind = rows["mail"].to_numpy(), rows["bought"].to_numpy()
arms = np.array(["none", "men", "women"])
trees = HistGradientBoostingRegressor(
    max_iter=60,
    learning_rate=0.05,
    max_leaf_nodes=8,
    min_samples_leaf=100,
    random_state=0,
)
values: dict[str, list[float]] = {}
sent: dict[str, list[float]] = {}
for r in range(ROUNDS):
    a = np.random.default_rng(r).random(len(y)) < 0.5
    b = ~a
    model = np.column_stack(
        [trees.fit(x[a & (mail == m)], y[a & (mail == m)]).predict(x[b]) for m in arms]
    )
    means = {
        k: [y[a & (mail == m) & (kind == k)].mean() for m in arms] for k in set(kind)
    }
    table = np.array([means[k] for k in kind[b]])
    rules = {f"everybody: {m}": np.full(b.sum(), m) for m in arms}
    rules["everybody by lot"] = np.random.default_rng(100 + r).choice(arms, b.sum())
    rules["best by table"] = arms[table.argmax(1)]
    rules["best by model"] = arms[model.argmax(1)]
    for name, wish in rules.items():
        lucky = mail[b] == wish
        values.setdefault(name, []).append(1000 * y[b][lucky].mean())
        sent.setdefault(name, []).append(float((wish == "women").mean()))
print("visits per 1,000 customers               women's mail for")
for name, v in values.items():
    print(f"  {name:22}{np.mean(v):7.1f} ± {np.std(v):.1f}{np.mean(sent[name]):18.0%}")
gain = np.array(values["best by model"]) - np.array(values["everybody: men"])
print(
    f"best by model minus men's mail for everybody: {gain.mean():+.1f} ± {gain.std():.1f}"
)
