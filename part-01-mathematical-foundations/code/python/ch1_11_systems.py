"""Chapter 1.11, L5: why attention divides by sqrt(d), and random-hyperplane hashing (SimHash)
for angles and approximate nearest-neighbour search.

Run:  python3 ch1_11_systems.py      (about 2 seconds)
"""
import math
import time

import numpy as np

rng = np.random.default_rng(111)

# --- 1. Dot products of random vectors grow like sqrt(d): scaled vs unscaled attention ---------
print("1. Attention over 128 keys with N(0, 1) query and key entries, 1,000 queries")
print("   d_k     std of q.k   unscaled: entropy (bits), top weight   scaled by 1/sqrt(d_k): entropy, top weight")
for dk in [16, 64, 256, 1_024]:
    q = rng.normal(size=(1_000, dk))
    K = rng.normal(size=(128, dk))
    logits = q @ K.T
    rows = []
    for z in (logits, logits / math.sqrt(dk)):
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        ent = -(p * np.log2(np.where(p > 0, p, 1))).sum(axis=1).mean()
        rows.append((ent, p.max(axis=1).mean()))
    print(f"   {dk:5,d}   {logits.std():10.2f}   {rows[0][0]:24.3f}   {rows[0][1]:10.3f}   "
          f"{rows[1][0]:32.3f}   {rows[1][1]:10.3f}")
print(f"   (uniform attention over 128 keys: {math.log2(128):.3f} bits)")

# --- 2. SimHash: the fraction of differing sign bits estimates the angle -----------------------
d, bits = 128, 256
print(f"\n2. SimHash with {bits} random hyperplanes in {d} dimensions, 2,000 pairs per angle")
print("   true angle   mean estimate   std of estimate")
H = rng.normal(size=(d, bits))
for deg in [10, 45, 90, 135]:
    theta = math.radians(deg)
    a = rng.normal(size=(2_000, d))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    r = rng.normal(size=(2_000, d))
    r -= (r * a).sum(axis=1, keepdims=True) * a                  # a direction orthogonal to a
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    b = math.cos(theta) * a + math.sin(theta) * r                # exactly theta away from a
    est = np.degrees(math.pi * np.mean((a @ H > 0) != (b @ H > 0), axis=1))
    print(f"   {deg:10d}   {est.mean():13.2f}   {est.std():15.2f}")

# --- 3. Approximate nearest neighbours: rank by Hamming distance, re-rank a short list ---------
N, d, nq = 100_000, 128, 500
db = rng.normal(size=(N, d)).astype(np.float32)
db /= np.linalg.norm(db, axis=1, keepdims=True)
targets = rng.integers(0, N, nq)
queries = db[targets] + 1.2 / math.sqrt(d) * rng.normal(size=(nq, d)).astype(np.float32)
queries /= np.linalg.norm(queries, axis=1, keepdims=True)

t0 = time.perf_counter()
exact = (queries @ db.T).argmax(axis=1)                          # brute-force cosine search
t_exact = time.perf_counter() - t0

planes = rng.normal(size=(d, 64)).astype(np.float32)
weights = (1 << np.arange(64, dtype=np.uint64)).astype(np.uint64)


def codes(x):
    return ((x @ planes > 0).astype(np.uint64) * weights).sum(axis=1, dtype=np.uint64)


db_codes = codes(db)
print(f"\n3. {N:,} unit vectors in {d} dimensions, {nq} queries near known points; 64-bit SimHash codes")
print(f"   exact search: {t_exact * 1e3:.0f} ms for all queries (recall 1 by definition)")
print(f"   memory: vectors {db.nbytes / 2**20:.1f} MiB, codes {db_codes.nbytes / 2**20:.2f} MiB")
print("   short list   share of database scored exactly   recall@1   time")
q_codes = codes(queries)
for short in [100, 1_000, 5_000]:
    t0 = time.perf_counter()
    hits = 0
    for i in range(nq):
        ham = np.bitwise_count(db_codes ^ q_codes[i])
        cand = np.argpartition(ham, short)[:short]
        best = cand[(db[cand] @ queries[i]).argmax()]
        hits += best == exact[i]
    t = time.perf_counter() - t0
    print(f"   {short:10,d}   {short / N:32.2%}   {hits / nq:8.3f}   {t * 1e3:5.0f} ms")
