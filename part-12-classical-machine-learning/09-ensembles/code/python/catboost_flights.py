"""CatBoost on the folds of practice.py. A script of its own because CatBoost 1.2.10 has no
wheels for Python 3.15: run it with Python 3.14, before practice.py."""

import json
import time

import numpy as np
from catboost import CatBoostClassifier
from sklearn.metrics import roc_auc_score

from flights import CATEGORICAL, FEATURES, by_day, daily_loss, load

flights = load()
y = flights["late"].to_numpy()
results = {}
print("CatBoost 1.2.10, learning rate 0.1, five folds of days")
for name, extra in (("18 features", []), ("and tailnum", ["tailnum"])):
    x = flights[FEATURES + extra].copy()
    categories = CATEGORICAL + extra
    x[categories] = x[categories].astype(str)
    p, trees, start = np.empty(len(y)), [], time.perf_counter()
    for train, valid, test in by_day(flights):
        model = CatBoostClassifier(
            iterations=5000,
            learning_rate=0.1,
            early_stopping_rounds=50,
            cat_features=categories,
            thread_count=2,
            random_seed=0,
            verbose=False,
            allow_writing_files=False,
        )
        model.fit(x[train], y[train], eval_set=(x[valid], y[valid]))
        p[test] = model.predict_proba(x[test])[:, 1]
        trees.append(model.tree_count_)
    seconds = (time.perf_counter() - start) / 5
    daily, auc = daily_loss(flights, p), float(roc_auc_score(y, p))
    results[name] = {
        "daily": [round(float(v), 6) for v in daily],
        "auc": auc,
        "trees": float(np.mean(trees)),
        "seconds": seconds,
    }
    print(
        f"   {name}: log loss {daily.sum() / len(y):.4f}, AUC {auc:.4f},"
        f" {np.mean(trees):.0f} trees, {seconds:.0f} s per fold"
    )
settings = model.get_all_params()
chosen = ("boosting_type", "bootstrap_type", "subsample", "l2_leaf_reg", "grow_policy")
print("   chosen by the library: " + ", ".join(f"{k}={settings[k]}" for k in chosen))
with open("catboost_flights.json", "w") as file:
    json.dump(results, file)
