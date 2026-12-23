"""Chapter 1.10 Information theory: entropy, coding, cross-entropy, KL divergence, mutual information.

Run:  python3 ch1_10_information.py
Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1 and scikit-learn 1.10.0.
"""
import bz2
import heapq
import lzma
import math
import zlib

import numpy as np
from scipy import optimize
from sklearn.feature_selection import mutual_info_regression

rng = np.random.default_rng(10)


def entropy(p, base=2.0):
    """H(p) = -sum p log p, with 0 log 0 = 0."""
    p = np.asarray(p, dtype=float)
    p = p[p > 0]
    return float(-(p * np.log(p)).sum() / math.log(base))


def cross_entropy(p, q, base=2.0):
    p, q = np.asarray(p, dtype=float), np.asarray(q, dtype=float)
    m = p > 0
    return float(-(p[m] * np.log(q[m])).sum() / math.log(base))


def kl(p, q, base=2.0):
    return cross_entropy(p, q, base) - entropy(p, base)


def huffman_lengths(p):
    """Code lengths of a Huffman code for probabilities p (ties broken by insertion order)."""
    heap = [(pi, i, [i]) for i, pi in enumerate(p)]
    heapq.heapify(heap)
    lengths = [0] * len(p)
    counter = len(p)
    while len(heap) > 1:
        p1, _, s1 = heapq.heappop(heap)
        p2, _, s2 = heapq.heappop(heap)
        for s in s1 + s2:
            lengths[s] += 1                       # every merge adds one bit to its members' codes
        heapq.heappush(heap, (p1 + p2, counter, s1 + s2))
        counter += 1
    return np.array(lengths)


# --- 1. Entropy of simple distributions ------------------------------------------------------
print("1. Entropy in bits")
for name, p in [("fair coin", [0.5, 0.5]), ("coin with P(heads) = 0.9", [0.9, 0.1]),
                ("coin with P(heads) = 0.99", [0.99, 0.01]), ("fair die", [1 / 6] * 6),
                ("(1/2, 1/4, 1/8, 1/8)", [0.5, 0.25, 0.125, 0.125]), ("uniform over 256 bytes", [1 / 256] * 256)]:
    print(f"   {name:<28} H = {entropy(p):.4f}")
dyadic = np.array([0.5, 0.25, 0.125, 0.125])
lens = huffman_lengths(dyadic)
print(f"   Huffman code for (1/2, 1/4, 1/8, 1/8): lengths {lens.tolist()}, average {dyadic @ lens:.4f} bits")

# --- 2. Coding an i.i.d. source: entropy, Huffman, general-purpose compressors ---------------
k = 8
zipf = 1 / np.arange(1, k + 1)
zipf /= zipf.sum()
n = 200_000
data = rng.choice(k, size=n, p=zipf).astype(np.uint8)
lens = huffman_lengths(zipf)
freq = np.bincount(data, minlength=k) / n
raw = data.tobytes()
print(f"\n2. {n:,} i.i.d. symbols from an 8-symbol Zipf distribution, one symbol per byte")
print(f"   entropy H(p)                        {entropy(zipf):.4f} bits/symbol")
print(f"   Huffman code, expected length       {zipf @ lens:.4f}   (lengths {lens.tolist()})")
print(f"   Huffman code, measured on the data  {freq @ lens:.4f}")
for name, comp in [("zlib level 9", lambda b: zlib.compress(b, 9)), ("bz2 level 9", lambda b: bz2.compress(b, 9)),
                   ("lzma preset 9", lambda b: lzma.compress(b, preset=9))]:
    print(f"   {name:<35} {8 * len(comp(raw)) / n:.4f}")
print("   (uncompressed: 8 bits/symbol; a fixed-length code needs log2(8) = 3)")

# --- 3. A source with memory: Markov chain, entropy rate vs marginal entropy -----------------
P = np.array([[0.90, 0.05, 0.03, 0.02],
              [0.10, 0.80, 0.05, 0.05],
              [0.05, 0.05, 0.85, 0.05],
              [0.20, 0.10, 0.10, 0.60]])
evals, evecs = np.linalg.eig(P.T)
pi = np.real(evecs[:, np.argmin(np.abs(evals - 1))])
pi /= pi.sum()                                     # stationary distribution
rate = float(sum(pi[i] * entropy(P[i]) for i in range(4)))
states = np.empty(n, dtype=np.uint8)
states[0] = 0
u = rng.random(n)
cum = P.cumsum(axis=1)
for t in range(1, n):
    states[t] = np.searchsorted(cum[states[t - 1]], u[t])
cond_lens = [huffman_lengths(P[i]) for i in range(4)]
order1 = sum(cond_lens[states[t - 1]][states[t]] for t in range(1, n)) / (n - 1)
marg_lens = huffman_lengths(pi)
order0 = float(np.mean(marg_lens[states]))
raw = states.tobytes()
print(f"\n3. {n:,} symbols from a 4-state Markov chain")
print(f"   marginal entropy H(pi)              {entropy(pi):.4f} bits/symbol   (stationary pi = {np.round(pi, 4).tolist()})")
print(f"   entropy rate sum_i pi_i H(P_i)      {rate:.4f}")
print(f"   order-0 Huffman (ignores memory)    {order0:.4f}")
print(f"   order-1 Huffman (one code per previous symbol) {order1:.4f}")
for name, comp in [("zlib level 9", lambda b: zlib.compress(b, 9)), ("bz2 level 9", lambda b: bz2.compress(b, 9)),
                   ("lzma preset 9", lambda b: lzma.compress(b, preset=9))]:
    print(f"   {name:<35} {8 * len(comp(raw)) / n:.4f}")

# --- 4. Cross-entropy and KL: the price of the wrong model -----------------------------------
p = zipf
q = np.full(k, 1 / k)                              # a model that believes all symbols equally likely
q2 = zipf[::-1].copy()                             # a model with the probabilities reversed
print("\n4. Coding Zipf data with a code designed for the wrong distribution q")
for name, model in [("q = p (the truth)", p), ("q uniform", q), ("q = p reversed", q2)]:
    l_q = huffman_lengths(model)
    print(f"   {name:<20} H(p,q) = {cross_entropy(p, model):.4f}   KL(p||q) = {kl(p, model):.4f}   "
          f"Huffman code for q on the data: {freq @ l_q:.4f} bits/symbol")
print(f"   asymmetry: KL(p||uniform) = {kl(p, q):.4f}, KL(uniform||p) = {kl(q, p):.4f}")

# --- 5. Cross-entropy training: the loss cannot go below H(Y|X) ------------------------------
d, classes = 5, 3
W_true = rng.normal(size=(d, classes)) * 1.5


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def sample(m):
    X = rng.normal(size=(m, d))
    probs = softmax(X @ W_true)
    y = (probs.cumsum(axis=1) > rng.random((m, 1))).argmax(axis=1)
    return X, y, probs


Xtr, ytr, _ = sample(5_000)
Xte, yte, Pte = sample(100_000)


def nll(w_flat, X, y):
    W = w_flat.reshape(d, classes)
    logits = X @ W
    logits = logits - logits.max(axis=1, keepdims=True)
    logp = logits - np.log(np.exp(logits).sum(axis=1, keepdims=True))
    return -logp[np.arange(len(y)), y].mean()


def nll_grad(w_flat, X, y):
    probs = softmax(X @ w_flat.reshape(d, classes))
    probs[np.arange(len(y)), y] -= 1
    return (X.T @ probs / len(y)).ravel()


fit = optimize.minimize(nll, np.zeros(d * classes), args=(Xtr, ytr), jac=nll_grad, method="L-BFGS-B")
W_hat = fit.x.reshape(d, classes)
Q = softmax(Xte @ W_hat)
cond_entropy = float(np.mean([entropy(row, math.e) for row in Pte]))          # H(Y|X) in nats
test_ce = nll(fit.x, Xte, yte)
per_point = -np.log(Q[np.arange(len(yte)), yte])
excess = float(np.mean([kl(Pte[i], Q[i], math.e) for i in range(len(Pte))]))
print(f"\n5. Softmax regression, {d} features, {classes} classes, 5,000 training and 100,000 test points (nats)")
print(f"   training cross-entropy                       {fit.fun:.4f}")
print(f"   test cross-entropy                           {test_ce:.4f}   (standard error {per_point.std() / math.sqrt(len(yte)):.4f})")
print(f"   H(Y|X) under the true model (the floor)      {cond_entropy:.4f}")
print(f"   mean KL(true || model) on the test set       {excess:.4f}   (floor + KL = {cond_entropy + excess:.4f})")
print(f"   true model's cross-entropy on the test labels {-np.log(Pte[np.arange(len(yte)), yte]).mean():.4f}")
print(f"   test accuracy {np.mean(Q.argmax(axis=1) == yte):.4f}; in bits the test loss is {test_ce / math.log(2):.4f}")

# --- 6. Mutual information of a bivariate Gaussian: truth vs estimators ----------------------
print("\n6. Mutual information of a bivariate Gaussian with correlation rho (nats)")
print("   rho    true I    samples   histogram (20 bins)   k-NN (scikit-learn, k = 3)")
for rho in [0.0, 0.5, 0.9]:
    true_mi = -0.5 * math.log(1 - rho**2) + 0.0          # + 0.0 turns -0.0 into 0.0
    for m in [200, 20_000]:
        z = rng.normal(size=(m, 2))
        x, yv = z[:, 0], rho * z[:, 0] + math.sqrt(1 - rho**2) * z[:, 1]
        joint, _, _ = np.histogram2d(x, yv, bins=20)
        pxy = joint / m
        px, py = pxy.sum(axis=1), pxy.sum(axis=0)
        nz = pxy > 0
        hist_mi = float((pxy[nz] * np.log(pxy[nz] / np.outer(px, py)[nz])).sum())
        knn_mi = float(mutual_info_regression(x[:, None], yv, n_neighbors=3, random_state=0)[0])
        print(f"   {rho:3.1f}   {true_mi:7.4f}   {m:7,d}   {hist_mi:19.4f}   {knn_mi:10.4f}")

# --- 7. Maximum entropy: a die whose mean is known to be 4.5 ---------------------------------
faces = np.arange(1, 7)


def mean_gap(lam):
    w = np.exp(lam * faces)
    return (w / w.sum()) @ faces - 4.5


lam = optimize.brentq(mean_gap, -5, 5)
p_me = np.exp(lam * faces)
p_me /= p_me.sum()
print("\n7. Maximum entropy on the faces 1..6 subject to mean 4.5")
print(f"   p = {np.round(p_me, 4).tolist()}, lambda = {lam:.4f}, H = {entropy(p_me):.4f} bits, mean {p_me @ faces:.4f}")
for alt in [[0, 0, 0, 0.5, 0.5, 0], [0, 0, 0.25, 0.25, 0.25, 0.25], [0.1, 0.1, 0, 0.1, 0.4, 0.3]]:
    print(f"   another distribution with mean {np.dot(alt, faces):.1f}, {alt}: H = {entropy(alt):.4f} bits")
