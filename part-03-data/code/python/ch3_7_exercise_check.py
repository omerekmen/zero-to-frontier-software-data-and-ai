"""Chapter 3.7: checks for the exercise answer sketches."""

import contextlib
import importlib
import io
import re
import time
from types import ModuleType

import numpy as np
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import cohen_kappa_score  # type: ignore[import-untyped]
from statsmodels.stats.inter_rater import (  # type: ignore[import-untyped]
    aggregate_raters,
    fleiss_kappa,
)


def quiet_import(name: str) -> ModuleType:
    """Run a layer's script as a module, without its printing, to reuse its data and functions."""
    with contextlib.redirect_stdout(io.StringIO()):
        return importlib.import_module(name)


# L2.1: the accuracy measured against noisy labels, from the true accuracy and the noise rate
with open("ch3_7_noise.out") as f:
    rows = re.findall(
        r"(\d+)% of labels flipped\s+accuracy ([\d.]+), vs noisy test labels ([\d.]+)",
        f.read(),
    )
for pct, true_acc, measured in rows[1:]:
    r, acc = int(pct) / 100, float(true_acc)
    print(
        f"L2.1 true {acc:.3f}, {r:.0%} flipped: a(1-r) + (1-a)r = {acc * (1 - r) + (1 - acc) * r:.3f}, measured {measured}"
    )

# L2.2: a threshold that brings back the complaints when 45% of them were missed in training
noise = quiet_import("ch3_7_noise")
rng = np.random.default_rng(37)
y_fit = np.where(noise.y_train, rng.random(len(noise.y_train)) >= 0.45, False)
prob = (
    LogisticRegression(max_iter=2000)
    .fit(noise.X_train, y_fit)
    .predict_proba(noise.X_test)[:, 1]
)
for t in [0.5, 0.3, 0.25, 0.2]:
    pred = prob >= t
    print(
        f"L2.2 threshold {t:.2f}: complaints found {pred[noise.y_test].mean():.1%},"
        f" accuracy {np.mean(pred == noise.y_test):.3f}"
    )

# L3.3: two annotators who agree a lot by chance
rng = np.random.default_rng(3)
first = rng.random(10_000) < 0.9  # each says "positive" for 90% of items, independently
second = rng.random(10_000) < 0.9
print(
    f"L3.3 raw agreement {np.mean(first == second):.3f}, Cohen's kappa {cohen_kappa_score(first, second):.3f}"
)

# L3.4: which annotators to keep, and how to combine them
agree = quiet_import("ch3_7_agreement")
for cols in [[0], [1, 2, 3], [0, 1, 2], [0, 1, 2, 3], [0, 1, 2, 3, 4]]:
    lab = agree.labels[:, cols]
    who = "".join(agree.names[c][0] for c in cols)
    mv = np.mean(agree.majority(lab) == agree.truth)
    ds = np.mean(agree.dawid_skene(lab)[0].argmax(axis=1) == agree.truth)
    print(f"L3.4 annotators {who:<5} majority vote {mv:.3f}, Dawid-Skene {ds:.3f}")

# L4.5: the label model with fewer rules, and with more or fewer hand labels to measure them
weak = quiet_import("ch3_7_weak")
names = list(weak.RULES)
truth = weak.truth[: weak.n_train]
for keep in [names, names[:5], names[:4]]:
    cols = [names.index(k) for k in keep]
    for n_dev in [50, 200, 1000]:
        p = weak.label_model(
            weak.L[: weak.n_train][:, cols], np.arange(n_dev), truth[:n_dev]
        )
        print(
            f"L4.5 {len(keep)} rules, {n_dev:>4} hand labels: label model right on {np.mean((p >= 0.5) == truth):.1%}"
        )

# L4.6: the Rust Dawid-Skene and Fleiss' kappa against Python
rust = np.loadtxt("data/ds_rust.csv", delimiter=",")
python = np.loadtxt("data/ds_python.csv", delimiter=",")
print(
    f"L4.6 largest difference between Rust and Python class probabilities: {np.abs(rust - python).max():.1e}"
)
print(
    f"     statsmodels Fleiss' kappa {fleiss_kappa(aggregate_raters(agree.labels)[0]):.6f}"
)
times = []
for _ in range(4):
    start = time.perf_counter()
    agree.dawid_skene(agree.labels)
    times.append(time.perf_counter() - start)
print(
    f"     Python Dawid-Skene, 50 rounds: {min(times) * 1e3:.1f} to {max(times) * 1e3:.1f} ms over 4 runs"
)

# L5.7: a generator that copies with a little noise passes the accuracy test, not the distance test
syn = quiet_import("ch3_7_synthetic")
accs, dists = [], []
for seed in range(20):
    rng = np.random.default_rng(seed)
    tr, te = syn.train_test_split(
        np.arange(len(syn.male)), test_size=0.3, random_state=seed, stratify=syn.male
    )
    scale = syn.M[tr].std(axis=0)
    fake = (
        syn.M[tr] + rng.normal(0, 0.01, syn.M[tr].shape) * scale
    )  # 1% of a standard deviation
    accs.append(
        syn.model.fit(syn.features(fake, syn.species[tr]), syn.male[tr]).score(
            syn.features(syn.M[te], syn.species[te]), syn.male[te]
        )
    )
    dists.append(float(np.median(syn.nearest(fake, syn.M[tr], scale))))
print(
    f"L5.7 copies + 1% noise: accuracy {np.mean(accs):.3f}, median distance to nearest real row {np.mean(dists):.3f}"
)
