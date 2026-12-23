"""Chapter 1.10, L5: prediction is compression, temperature, label smoothing, and the log N cap of InfoNCE.

Run:  python3 ch1_10_language.py      (about 10 seconds)
The corpus is the first 1,000,000 bytes of the Python standard library's top-level .py files in
sorted order, so the numbers in section 1 depend slightly on your Python version (3.15.2 here).
"""
import bz2
import lzma
import math
import sysconfig
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

# --- 1. Prediction is compression: adaptive context models vs general-purpose compressors -----
stdlib = Path(sysconfig.get_paths()["stdlib"])
corpus = b"".join(f.read_bytes() for f in sorted(stdlib.glob("*.py")))[:1_000_000]
n = len(corpus)


def adaptive_code_length(data, order, alpha):
    """Total bits to encode data with an adaptive order-k model: p(x | last k bytes) from running
    counts with add-alpha smoothing over 256 symbols. Arithmetic coding achieves this within 2 bytes."""
    counts = defaultdict(lambda: np.zeros(256))
    totals = defaultdict(float)
    bits = 0.0
    for t in range(len(data)):
        ctx = data[max(0, t - order):t]
        c = counts[ctx]
        bits -= math.log2((c[data[t]] + alpha) / (totals[ctx] + 256 * alpha))
        c[data[t]] += 1
        totals[ctx] += 1
    return bits


print(f"1. Compressing {n:,} bytes of Python source (bits per byte; raw text is 8)")
print("   adaptive order-k model, add-alpha counts:")
for order in range(5):
    best = min((adaptive_code_length(corpus, order, a), a) for a in [0.01, 0.05, 0.2])
    print(f"   order {order}  {best[0] / n:6.3f}   (best alpha of 0.01, 0.05, 0.2: {best[1]})")
for name, comp in [("zlib level 9", lambda b: zlib.compress(b, 9)), ("bz2 level 9", lambda b: bz2.compress(b, 9)),
                   ("lzma preset 9", lambda b: lzma.compress(b, preset=9))]:
    print(f"   {name:<13} {8 * len(comp(corpus)) / n:6.3f}")

# --- 2. Temperature: dividing the logits by T changes the entropy of the prediction ----------
logits = np.log(1 / np.arange(1, 51))              # a Zipf-shaped next-token distribution over 50 tokens
print("\n2. Softmax(logits / T) for Zipf-shaped logits over 50 tokens")
print("   T       entropy (bits)   P(top token)   perplexity 2^H")
for T in [0.25, 0.5, 1.0, 2.0, 4.0]:
    z = logits / T
    p = np.exp(z - z.max())
    p /= p.sum()
    h = float(-(p * np.log2(p)).sum())
    print(f"   {T:4.2f}    {h:14.4f}   {p.max():12.4f}   {2**h:14.2f}")
print(f"   (uniform over 50 tokens: {math.log2(50):.4f} bits)")

# --- 3. Label smoothing: the loss-minimizing prediction and its logit gap --------------------
K = 10
print(f"\n3. Label smoothing with {K} classes: target (1 - eps) on the true class, eps / K spread over all")
print("   eps     minimum loss (nats)   best P(true class)   logit gap true vs other")
for eps in [0.0, 0.05, 0.1, 0.2]:
    target = np.full(K, eps / K)
    target[0] += 1 - eps
    nz = target > 0
    h = float(-(target[nz] * np.log(target[nz])).sum()) + 0.0   # cross-entropy is minimized by q = target
    gap = math.inf if eps == 0 else math.log(target[0] / target[1])
    print(f"   {eps:4.2f}    {h:19.4f}   {target[0]:18.4f}   {gap:9.4f}")

# --- 4. InfoNCE estimates mutual information but can never exceed log N ----------------------
rng = np.random.default_rng(11)
rho = 0.999
true_mi = -0.5 * math.log(1 - rho**2)


def critic(x, y):
    """The optimal critic: log p(y | x) - log p(y) for the bivariate Gaussian, up to a constant."""
    s2 = 1 - rho**2
    return -(y[None, :] - rho * x[:, None]) ** 2 / (2 * s2) + y[None, :] ** 2 / 2


print(f"\n4. InfoNCE with the optimal critic, bivariate Gaussian with rho = {rho}: true I = {true_mi:.4f} nats")
print("   batch N    log N     InfoNCE estimate (mean of 200 batches)")
for N in [4, 16, 64, 256, 1024]:
    vals = []
    for _ in range(200):
        x = rng.normal(size=N)
        y = rho * x + math.sqrt(1 - rho**2) * rng.normal(size=N)
        f = critic(x, y)                            # f[i, j] scores pair (x_i, y_j); positives on the diagonal
        m = f.max(axis=1, keepdims=True)
        log_mean = m[:, 0] + np.log(np.exp(f - m).mean(axis=1))
        vals.append(np.mean(np.diag(f) - log_mean))
    print(f"   {N:7,d}    {math.log(N):5.3f}    {np.mean(vals):6.4f}")
