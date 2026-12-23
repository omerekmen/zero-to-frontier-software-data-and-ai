"""Chapter 3.9: numbers for the exercise answer sketches."""

import contextlib
import hashlib
import importlib
import io
from pathlib import Path
from types import ModuleType

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestClassifier  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]


def quiet_import(name: str) -> ModuleType:
    """Run a layer's script as a module, without its printing, to reuse its data and functions."""
    with contextlib.redirect_stdout(io.StringIO()):
        return importlib.import_module(name)


# L1.1: how many random answers match 188,667 answers from volunteers?
sampling = quiet_import("ch3_9_sampling")
print("L1.1 random sample size   95% of 500 samples within")
for size in [100, 250, 500, 1_000]:
    est = [
        sampling.people.sample(size, seed=s)["stars"].to_numpy().mean()
        for s in range(500)
    ]
    band = np.quantile(np.abs(np.array(est) - sampling.truth), 0.95)
    print(f"     {size:20,}   {band:.3f}")

# L1.2: birth month instead of the full birth date
uniq = quiet_import("ch3_9_uniqueness")
people = uniq.people.with_columns(birth_month=pl.col("birth_date").dt.truncate("1mo"))
for cols in [["postcode", "birth_month", "sex"], ["district", "birth_date", "sex"]]:
    size = people.group_by(cols).len()["len"].to_numpy()
    alone, small = (size == 1).sum() / len(people), size[size < 5].sum() / len(people)
    print(f"L1.2 {' + '.join(cols):<30} alone {alone:5.1%}, under 5 {small:5.1%}")

# L2.3: keep only the first 6 hex digits (24 bits) of each hash
phones = Path("data/phones.txt").read_text().split()
short = {hashlib.sha256(p.encode()).hexdigest()[:6] for p in phones}
alike = sum(
    hashlib.sha256(str(n).encode()).hexdigest()[:6] in short
    for n in range(600_000_000, 601_000_000)
)
real = sum(p.startswith("600") for p in phones)
print(f"L2.3 numbers starting 600 that look like a short pseudonym: {alike}")
print(f"     really riders: {real}; the other {alike - real} only look like them")
print(f"     numbers per short pseudonym among all 200 million: {200e6 / 16**6:.1f}")

# L3.4: average fare per city with differential privacy: clip, add noise to sum and count
rides = pl.read_parquet("data/rides.parquet")
rng = np.random.default_rng(16)
eps, cap = 1.0, 30.0
print(f"L3.4 average fare, epsilon {eps}: half for the sum, half for the count")
for city in ["Madrid", "Seville"]:
    fares = rides.filter(pl.col("city") == city)["fare_eur"].to_numpy()
    for size in [len(fares), 100]:
        x = fares[:size]
        clipped = np.minimum(x, cap)  # one rider changes the sum by at most 30 euros
        noisy_sum = clipped.sum() + rng.laplace(0, cap / (eps / 2))
        noisy_count = len(x) + rng.laplace(0, 1 / (eps / 2))
        true, private = x.mean(), noisy_sum / noisy_count
        print(f"     {city:<8} {size:7,} rides: true {true:.3f}, private {private:.3f}")

# L4.5: more shards forget faster, but each shard learns from less data
dele = quiet_import("ch3_9_deletion")
shard_rng = np.random.default_rng(1)
print("L4.5 shards   test AUC   seconds per shard")
for shards in [5, 10, 20, 50]:
    assign = shard_rng.integers(0, shards, len(dele.train))
    fitted = [dele.timed_fit(dele.train[assign == s]) for s in range(shards)]
    auc = roc_auc_score(dele.y[dele.test], dele.sisa_predict([m for m, _ in fitted]))
    print(f"     {shards:6d} {auc:10.3f} {np.mean([sec for _, sec in fitted]):12.2f}")

# L4.6: Rust and Python recover the same phone numbers
rust = Path("data/phones_found_rust.txt").read_text().split()
print(f"L4.6 Rust recovered every number: {rust == sorted(phones)}")
print(f"     {Path('ch3_9_pseudonyms.out').read_text().splitlines()[3].strip()}")
print(f"     {Path('../rust/ch3_9/main.out').read_text().splitlines()[1]}")

# L5.7: leaf size against generalization and leakage
mem = quiet_import("ch3_9_membership")
print("L5.7 leaf size   train acc   test acc   attack AUC")
for leaf in [1, 2, 5, 10, 20, 50, 100]:
    forest = RandomForestClassifier(300, min_samples_leaf=leaf, random_state=0)
    forest.fit(mem.X[mem.member], mem.y[mem.member])
    p_true = forest.predict_proba(mem.X)[np.arange(mem.n), mem.y]
    train_acc = forest.score(mem.X[mem.member], mem.y[mem.member])
    test_acc = forest.score(mem.X[~mem.member], mem.y[~mem.member])
    attack = roc_auc_score(mem.member, p_true)
    print(f"     {leaf:9d} {train_acc:11.3f} {test_acc:10.3f} {attack:12.3f}")
