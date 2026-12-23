# 1.10 Information theory

[Contents](../README.md) · [Part I](README.md) · [← 1.9 Optimization](09-optimization.md) · [1.11 High-dimensional geometry →](11-high-dimensional-geometry.md) · [Code](code/)

Every classification loss in this encyclopedia is a cross-entropy, every language model is scored in bits or nats, and every lossless compressor is a probability model in disguise. Information theory, founded by Claude Shannon in 1948, supplies the vocabulary behind all three. *Entropy* measures uncertainty, *cross-entropy* the cost of predicting with the wrong distribution, *KL divergence* the gap between the two, and *mutual information* how much one variable tells about another. This chapter builds each quantity from first principles, measures it in code, and connects it to the losses, metrics and training objectives of machine learning.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | Information as surprise, cross-entropy and KL | Compute entropy, cross-entropy and KL divergence by hand, read a loss in bits or nats, and explain why log loss is the standard classification loss |
| L3 | + Joint, conditional and mutual information, Python | Use conditional entropy and mutual information, build a Huffman code, know why a loss cannot fall below H(Y\|X), and estimate mutual information aware of the pitfalls |
| L4 | + Theory, Rust | Prove Gibbs' inequality and the source coding bounds, use chain rules and the data processing inequality, derive maximum-entropy distributions, and implement Huffman and arithmetic coding |
| L5 | + Architecture | Report perplexity and bits per byte correctly, use temperature and label smoothing knowingly, apply KL terms in distillation, RLHF and VAEs, and read contrastive losses as mutual-information bounds |

**Prerequisites.** Discrete and continuous distributions and expectations from chapter [1.7](07-probability.md), maximum likelihood from chapter [1.8](08-statistics-and-inference.md), and logarithms. The L4 layer uses Jensen's inequality, restated where it is needed. The Markov chains used as example sources are defined where they first appear. The L5 layer assumes the training loop of chapter [1.9](09-optimization.md).

## [L2] Information as surprise

### Surprise and bits

Learning that an event of probability p happened is informative in proportion to how unexpected it was. Shannon measured that *surprise* as

```math
I(x) = -\log_2 p(x) \quad \text{bits.}
```

A fair coin landing heads (p = 1/2) carries 1 bit, an event of probability 1/8 carries 3 bits, and a certain event carries 0. The logarithm is what makes surprises of independent events add: the probabilities multiply, so their logarithms sum. The base only sets the unit. Base 2 gives *bits*; the natural logarithm gives *nats*, the unit of most machine learning code, and 1 nat = 1/ln 2 ≈ 1.443 bits.

### Entropy: average surprise

The *entropy* of a random variable is its expected surprise:

```math
H(X) = \mathbb{E}\bigl[-\log_2 p(X)\bigr] = -\sum_x p(x)\log_2 p(x).
```

| Distribution | Entropy (bits) |
| --- | --- |
| Fair coin | 1.0000 |
| Coin with P(heads) = 0.9 | 0.4690 |
| Coin with P(heads) = 0.99 | 0.0808 |
| Fair die | 2.5850 |
| (1/2, 1/4, 1/8, 1/8) | 1.7500 |
| Uniform over the 256 byte values | 8.0000 |

The values come from section 1 of the Python layer. Entropy is zero for a certain outcome and largest, log₂ K bits, for the uniform distribution over K outcomes. Everything in between measures how predictable the variable is.

![A coin carries at most 1 bit, at P(heads) = 1/2. computed from the formula; marked points as in ch1_10_information.py section 1](images/10-1-a-coin-carries-at-most-1.png)

*computed from the formula; marked points as in ch1\_10\_information.py section 1*

The chart shows why heavily biased coins are cheap to describe. Entropy also has an operational meaning: it is the smallest average number of bits per symbol that any lossless code can achieve (the L4 layer proves it). For the distribution (1/2, 1/4, 1/8, 1/8) the codes 0, 10, 110 and 111 achieve exactly 1.75 bits per symbol: frequent symbols get short codewords and rare ones long codewords. That is the idea behind Morse code, Huffman coding and every compressor since.

Think of entropy as the number of well-chosen yes/no questions needed, on average, to identify the outcome. For the fair die the answer is 2.585 questions, so between 2 and 3: no single scheme of questions gets every outcome in 2, but a long run of rolls coded together needs only 2.585 bits per roll.

## [L2] Cross-entropy and KL divergence

### The cost of believing the wrong distribution

Suppose the data come from a distribution p, but you predict, or design your code, using a model q. Your average surprise is then measured with q's probabilities but weighted by p's frequencies. That is the *cross-entropy*:

```math
H(p, q) = -\sum_x p(x)\log q(x).
```

It is never smaller than H(p), and the excess is the *Kullback–Leibler divergence*:

```math
\mathrm{KL}(p \,\Vert\, q) = \sum_x p(x)\log\frac{p(x)}{q(x)} = H(p, q) - H(p) \;\ge\; 0,
```

with equality only when q = p. In coding terms, KL(p‖q) is the number of extra bits per symbol you pay for using a code built for q on data from p. Section 4 of the Python layer measures it on an eight-symbol Zipf source with entropy 2.6197 bits:

| Model q used to build the code | H(p, q) | KL(p‖q) |
| --- | --- | --- |
| q = p, the truth | 2.6197 | 0 |
| q uniform | 3.0000 | 0.3803 |
| q = p with its probabilities reversed | 3.8903 | 1.2706 |

KL is not a distance. It is asymmetric: KL(p‖uniform) = 0.3803 bits, but KL(uniform‖p) = 0.3549. It can be infinite: if q gives probability 0 to anything p can produce, the code has no codeword for it. The asymmetry matters in practice. Minimizing KL(p‖q) over q forces q to cover everything p can do (*mass-covering*), while minimizing KL(q‖p) lets q concentrate on one region where p is large (*mode-seeking*). Maximum likelihood does the first; the variational inference of the L5 layer does the second.

### Log loss is cross-entropy

A classifier outputs a distribution q(y | x) over classes. Its loss on one example with true label y is the surprise of that label, −log q(y | x), the *log loss* or *negative log-likelihood*. Averaged over a dataset it is the cross-entropy between the labels and the model's predictions, so training with it is maximum likelihood (chapter [1.8](08-statistics-and-inference.md)). For example, if the true class is the second of three and the model predicts (0.2, 0.7, 0.1), the loss is −ln 0.7 = 0.357 nats, or 0.515 bits. PyTorch and most frameworks use natural logarithms, so their losses are in nats; divide by ln 2 ≈ 0.693 to get bits.

Log loss rewards honest probabilities, not just correct answers. Predicting 0.7 for the right class costs 0.357 nats. Predicting 0.99 costs only 0.010, but predicting 0.01 for the right class costs 4.6 nats, and 10⁻⁶ costs 13.8. A confident mistake costs far more than a hesitant one, which is why a model trained on log loss learns calibrated probabilities rather than overconfident guesses (as long as it does not overfit), and why accuracy alone cannot replace it.

## [L3] Joint, conditional and mutual information

### Conditional entropy and the chain rule

For two variables, the *joint entropy* H(X, Y) is the entropy of the pair, and the *conditional entropy* H(Y | X) = Σₓ p(x) H(Y | X = x) is the uncertainty left in Y once X is known, averaged over x. They are tied by the *chain rule*:

```math
H(X, Y) = H(X) + H(Y \mid X).
```

Knowing more never increases uncertainty on average: H(Y | X) ≤ H(Y). A single observation can, though. Learning a surprising symptom can make a diagnosis less certain.

### Mutual information

The reduction in uncertainty is the *mutual information*:

```math
I(X; Y) = H(Y) - H(Y \mid X) = H(X) - H(X \mid Y) = \mathrm{KL}\bigl(p(x, y) \,\Vert\, p(x)\,p(y)\bigr).
```

It is symmetric, never negative, and zero exactly when X and Y are independent. Unlike correlation it detects any kind of dependence, not just linear trends. For a bivariate Gaussian with correlation ρ it has the closed form I = −½ ln(1 − ρ²): 0.1438 nats at ρ = 0.5, 0.8304 nats at ρ = 0.9.

### Sources with memory

For a sequence, the right measure is the *entropy rate*, the conditional entropy of the next symbol given the past. For a stationary Markov chain, where the next symbol depends only on the current one, it is Σᵢ πᵢ H(Pᵢ): the entropy of each row of the transition matrix P, weighted by the stationary distribution π. Section 3 of the Python layer uses a sticky four-state chain. Its symbols, taken one at a time, have entropy 1.7545 bits, but its entropy rate is only 0.8309 bits, because each symbol mostly repeats the last. A Huffman code that ignores the memory spends 1.819 bits per symbol. One Huffman code per previous symbol spends 1.243, still far above 0.83 because a Huffman codeword is at least 1 bit long. lzma, which exploits repeats, reaches 1.045. The arithmetic coder of the Rust layer removes the 1-bit floor and reaches 0.8313.

### Why a loss cannot reach zero

For a classifier q(y | x) evaluated on data from p(x, y), the expected log loss splits into two parts:

```math
\mathbb{E}\bigl[-\log q(Y \mid X)\bigr] = H(Y \mid X) + \mathbb{E}_X\bigl[\mathrm{KL}\bigl(p(\cdot \mid X) \,\Vert\, q(\cdot \mid X)\bigr)\bigr].
```

The first term is the noise in the labels themselves, which no model can remove (*aleatoric* uncertainty). The second is the model's error, which more data or a better model can shrink. Section 5 of the Python layer checks the split on synthetic data where the true conditional distribution is known. A softmax regression reaches a test loss of 0.5384 nats (standard error 0.0022) against a floor H(Y | X) = 0.5382 and a measured KL of 0.0010. When a validation loss stops improving, the useful question is how far it is from that floor, and the floor is rarely zero.

### Estimating mutual information is hard

Mutual information is defined by the true distribution, which is never available, and the obvious estimator is badly biased. Discretize both variables into bins and compute the mutual information of the histogram: with 200 samples and 20 × 20 bins, two *independent* Gaussians appear to share 0.66 nats. The bias grows with the number of cells divided by the sample size, and at 20,000 samples it has fallen to 0.008. The k-nearest-neighbour estimator of Kraskov, Stögbauer and Grassberger (2004), which scikit-learn's `mutual_info_regression` implements, gives 0.003 at 200 samples. It is the better default, but every estimator struggles when the true mutual information is large, a limit the L5 layer meets again in contrastive learning.

## [L3] Python: every quantity, measured

The script computes entropies, builds Huffman codes, compares them with Python's three general-purpose compressors on an independent and a Markov source, prices a wrong model in bits, splits a classifier's test loss into its floor and its excess, tests two mutual-information estimators against the exact value, and solves a maximum-entropy problem for the L4 layer. It runs in under three seconds.

```python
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
```

Output:

```text
1. Entropy in bits
   fair coin                    H = 1.0000
   coin with P(heads) = 0.9     H = 0.4690
   coin with P(heads) = 0.99    H = 0.0808
   fair die                     H = 2.5850
   (1/2, 1/4, 1/8, 1/8)         H = 1.7500
   uniform over 256 bytes       H = 8.0000
   Huffman code for (1/2, 1/4, 1/8, 1/8): lengths [1, 2, 3, 3], average 1.7500 bits

2. 200,000 i.i.d. symbols from an 8-symbol Zipf distribution, one symbol per byte
   entropy H(p)                        2.6197 bits/symbol
   Huffman code, expected length       2.6816   (lengths [2, 2, 3, 3, 4, 4, 4, 4])
   Huffman code, measured on the data  2.6806
   zlib level 9                        3.1386
   bz2 level 9                         2.9884
   lzma preset 9                       2.8323
   (uncompressed: 8 bits/symbol; a fixed-length code needs log2(8) = 3)

3. 200,000 symbols from a 4-state Markov chain
   marginal entropy H(pi)              1.7545 bits/symbol   (stationary pi = [0.4841, 0.2158, 0.2213, 0.0788])
   entropy rate sum_i pi_i H(P_i)      0.8309
   order-0 Huffman (ignores memory)    1.8190
   order-1 Huffman (one code per previous symbol) 1.2434
   zlib level 9                        1.1110
   bz2 level 9                         1.0925
   lzma preset 9                       1.0453

4. Coding Zipf data with a code designed for the wrong distribution q
   q = p (the truth)    H(p,q) = 2.6197   KL(p||q) = 0.0000   Huffman code for q on the data: 2.6806 bits/symbol
   q uniform            H(p,q) = 3.0000   KL(p||q) = 0.3803   Huffman code for q on the data: 3.0000 bits/symbol
   q = p reversed       H(p,q) = 3.8903   KL(p||q) = 1.2706   Huffman code for q on the data: 3.6691 bits/symbol
   asymmetry: KL(p||uniform) = 0.3803, KL(uniform||p) = 0.3549

5. Softmax regression, 5 features, 3 classes, 5,000 training and 100,000 test points (nats)
   training cross-entropy                       0.5420
   test cross-entropy                           0.5384   (standard error 0.0022)
   H(Y|X) under the true model (the floor)      0.5382
   mean KL(true || model) on the test set       0.0010   (floor + KL = 0.5392)
   true model's cross-entropy on the test labels 0.5372
   test accuracy 0.7717; in bits the test loss is 0.7767

6. Mutual information of a bivariate Gaussian with correlation rho (nats)
   rho    true I    samples   histogram (20 bins)   k-NN (scikit-learn, k = 3)
   0.0    0.0000       200                0.6561       0.0031
   0.0    0.0000    20,000                0.0081       0.0072
   0.5    0.1438       200                0.7101       0.1860
   0.5    0.1438    20,000                0.1487       0.1471
   0.9    0.8304       200                1.1257       0.8811
   0.9    0.8304    20,000                0.7844       0.8330

7. Maximum entropy on the faces 1..6 subject to mean 4.5
   p = [0.0544, 0.0788, 0.1142, 0.1654, 0.2398, 0.3475], lambda = 0.3710, H = 2.3279 bits, mean 4.5000
   another distribution with mean 4.5, [0, 0, 0, 0.5, 0.5, 0]: H = 1.0000 bits
   another distribution with mean 4.5, [0, 0, 0.25, 0.25, 0.25, 0.25]: H = 2.0000 bits
   another distribution with mean 4.5, [0.1, 0.1, 0, 0.1, 0.4, 0.3]: H = 2.0464 bits
```

**Reading it.** Section 2 shows the hierarchy every compressor lives in. The entropy, 2.6197 bits, is the floor. Huffman's whole-bit codewords cost 0.06 bits more, and general-purpose compressors, which must discover the distribution as they go, cost more again: lzma 2.83, bz2 2.99 and zlib 3.14, worse than the 3 bits of a fixed-length code for eight symbols. Section 3 shows that modelling the memory is worth far more than coding cleverly: knowing the previous symbol cuts the floor from 1.75 to 0.83 bits. In section 4 the Huffman code built for the reversed model costs 3.67 bits rather than its cross-entropy, 3.89, because whole-bit codeword lengths only approximate −log₂ q. Here the rounding happens to help. In section 5 the gap between the test loss and the floor, 0.0002 nats, is smaller than its standard error: with 5,000 training points a correctly specified model leaves almost nothing to learn. Section 6 is a warning about any mutual information you did not compute from a known distribution.

## [L4] Theory

### Gibbs' inequality and what follows from it

Jensen's inequality says that for a concave function such as the logarithm, E\[log Z\] ≤ log E\[Z\]. Apply it to Z = q(X)/p(X) with X drawn from p:

```math
-\mathrm{KL}(p \,\Vert\, q) = \sum_{x:\,p(x) \gt 0} p(x)\log\frac{q(x)}{p(x)} \;\le\; \log \sum_{x:\,p(x) \gt 0} q(x) \;\le\; \log 1 = 0.
```

Equality needs q/p constant on the support of p and q to put all its mass there, that is, q = p. Most inequalities of the chapter are this one in disguise:

- H(X) ≤ log K, because KL(p ‖ uniform) = log K − H(p) ≥ 0.
- I(X; Y) ≥ 0, because it is a KL divergence, and so H(Y | X) ≤ H(Y).
- H(p, q) ≥ H(p) with equality only at q = p. The expected log loss is minimized only by reporting the true probabilities, which makes log loss a *strictly proper scoring rule*: a forecaster cannot gain by misreporting.

### Prefix codes and the Kraft inequality

A *prefix code* assigns codewords so that none is the beginning of another, which lets a decoder read a bit stream without separators. Binary codeword lengths ℓ₁, …, ℓₖ belong to some prefix code if and only if

```math
\sum_i 2^{-\ell_i} \le 1 \qquad \text{(Kraft inequality).}
```

Necessity: a codeword of length ℓ claims the fraction 2⁻ˡ of all infinite bit strings, namely those that start with it, and prefix-freeness makes these claims disjoint. Sufficiency is constructive. Sort the lengths, give the shortest codeword the value 0, and give each next one the previous value plus one, shifted left whenever the length grows. This is the *canonical* code that the Rust layer builds. McMillan showed that the same inequality holds for every uniquely decodable code, so nothing is lost by insisting on prefix codes.

### The source coding theorem

For every prefix code, the expected length L = Σ pᵢℓᵢ satisfies L ≥ H(X) in bits. Let c = Σ 2⁻ˡⁱ ≤ 1 and rᵢ = 2⁻ˡⁱ/c, a probability distribution. Then

```math
L - H(X) = \sum_i p_i \ell_i + \sum_i p_i \log_2 p_i = \mathrm{KL}(p \,\Vert\, r) - \log_2 c \;\ge\; 0.
```

Conversely, the Shannon lengths ℓᵢ = ⌈−log₂ pᵢ⌉ satisfy Kraft and give L < H(X) + 1. Coding blocks of n symbols together spreads that one bit over n symbols, so the cost per symbol tends to H(X). Huffman's algorithm (1952), which repeatedly merges the two least likely symbols, finds an optimal prefix code: 2.6816 bits against an entropy of 2.6197 for the Zipf source of the Python layer. *Arithmetic coding* (Rissanen, 1976; Pasco, 1976) avoids whole-bit codewords altogether. It codes an entire sequence as one number in \[0, 1) using about −log₂ P(sequence) + 2 bits, so any probability model, adaptive or conditional, becomes a compressor whose cost per symbol is the model's cross-entropy on the data. The Rust layer measures that within a few bits in 10 million.

Shannon's original argument looked at long sequences. For independent draws, −(1/n) log₂ p(X₁, …, Xₙ) is an average of n independent surprises, so by the law of large numbers it converges to H(X). Almost all the probability therefore sits on about 2ⁿᴴ *typical sequences*, each with probability close to 2⁻ⁿᴴ, and indexing them takes nH bits. This is the *asymptotic equipartition property*.

### Chain rules and the data processing inequality

Entropy and mutual information decompose step by step:

```math
H(X_1, \dots, X_n) = \sum_{i=1}^{n} H(X_i \mid X_1, \dots, X_{i-1}), \qquad I(X; Y, Z) = I(X; Y) + I(X; Z \mid Y).
```

The first is what an autoregressive language model computes: the log-probability of a text is the sum of the log-probabilities of each token given those before it. The second gives the *data processing inequality*. If X → Y → Z form a Markov chain, so that Z depends on X only through Y, then I(X; Z | Y) = 0. Expanding I(X; Y, Z) both ways gives I(X; Y) = I(X; Z) + I(X; Y | Z) ≥ I(X; Z). No processing of Y, deterministic or random, can increase the information it carries about X. Every layer of a network computes a function of the previous layer, so the information about the input can only fall from layer to layer, and a good representation is one that discards what the task does not need. Equality holds when Z is a *sufficient statistic* of Y for X.

### Fano's inequality

If X takes K values and is estimated from Y with error probability Pₑ, then

```math
H(X \mid Y) \le H_b(P_e) + P_e \log_2 (K - 1) \quad\Longrightarrow\quad P_e \ge \frac{H(X \mid Y) - 1}{\log_2 K},
```

where H\_b is the binary entropy. If the label remains uncertain given the features, no classifier can be accurate, however it is built. Fano's inequality is the standard tool for proving lower bounds on what any learning algorithm can achieve.

### Maximum entropy

Among all distributions that satisfy constraints E\[fⱼ(X)\] = cⱼ, which has the largest entropy? Setting the derivative of the Lagrangian to zero gives the *exponential family* p(x) ∝ exp(Σⱼ λⱼ fⱼ(x)). Gibbs' inequality proves it is the maximum. For any feasible q, the cross-entropy −Σ q log p depends on q only through the constrained expectations, so it equals H(p), and therefore H(q) = H(p) − KL(q ‖ p) ≤ H(p). Jaynes (1957) proposed this as a principle of inference: assume nothing beyond what you know. In section 7 of the Python layer the only fact known about a die is that its mean is 4.5, and the maximum-entropy answer is pᵢ ∝ e^(0.3710 i), with entropy 2.3279 bits. Other distributions with the same mean, such as half the mass on 4 and half on 5, have less (1.0, 2.0 and 2.0464 bits for the three tried). A fixed mean on \[0, ∞) gives the exponential distribution, a fixed mean and variance on the real line gives the Gaussian, and fixed expected feature values per class give the softmax: multinomial logistic regression is the maximum-entropy classifier.

### Maximum likelihood is KL minimization

For data from p and a model pθ,

```math
\mathrm{KL}(p \,\Vert\, p_\theta) = -H(p) - \mathbb{E}_{X\sim p}\bigl[\log p_\theta(X)\bigr].
```

The first term does not depend on θ, so minimizing the forward KL, minimizing the cross-entropy and maximizing the expected log-likelihood are the same problem. With the empirical distribution of a training set in place of p, it is exactly training with log loss. The reverse direction appears in variational inference: for any distribution q over latent variables z, log p(x) = ELBO(q) + KL(q(z) ‖ p(z | x)), so maximizing the evidence lower bound (ELBO) pushes q toward the posterior in the mode-seeking direction.

### Continuous variables

For a density f the *differential entropy* is h(X) = −∫ f log f. A Gaussian with variance σ² has h = ½ ln(2πeσ²) nats, the largest of any density with that variance. Differential entropy is not a count of bits. It can be negative (a uniform density on \[0, a\] has h = ln a), and it shifts under rescaling, h(aX) = h(X) + ln|a|. Differences keep their meaning, though. KL divergence and mutual information are unchanged by invertible transformations of the variables, and for the bivariate Gaussian I(X; Y) = h(Y) − h(Y | X) = ½ ln(2πe) − ½ ln(2πe(1 − ρ²)) = −½ ln(1 − ρ²), the exact value the estimators of the Python layer were tested against.

## [L4] Rust: Huffman and arithmetic coding

The crate `infotheory` implements the entropy functions, a canonical Huffman coder, and an integer arithmetic coder in the style of Witten, Neal and Cleary (1987) driven by adaptive frequency models. With one model per previous symbol, the arithmetic coder becomes the order-1 compressor that the Python layer could only describe. Test data come from the `prob` crate of chapter [1.7](07-probability.md).

```toml
[package]
name = "infotheory"
version = "0.1.0"
edition = "2024"

[dependencies]
prob = { path = "../prob" }
```

`src/lib.rs`, without its tests:

```rust
//! Chapter 1.10: entropy, cross-entropy and KL divergence; canonical Huffman coding;
//! and an adaptive arithmetic coder that turns any probability model into a compressor.

use std::cmp::Reverse;
use std::collections::BinaryHeap;

/// Entropy in bits, with 0 log 0 = 0.
pub fn entropy(p: &[f64]) -> f64 {
    p.iter().filter(|&&x| x > 0.0).map(|&x| -x * x.log2()).sum()
}

/// Cross-entropy H(p, q) in bits.
pub fn cross_entropy(p: &[f64], q: &[f64]) -> f64 {
    p.iter()
        .zip(q)
        .filter(|(pi, _)| **pi > 0.0)
        .map(|(pi, qi)| -pi * qi.log2())
        .sum()
}

/// KL(p || q) in bits.
pub fn kl(p: &[f64], q: &[f64]) -> f64 {
    cross_entropy(p, q) - entropy(p)
}

/// Writes bits most significant first.
#[derive(Default)]
pub struct BitWriter {
    pub bytes: Vec<u8>,
    current: u8,
    filled: u32,
}

impl BitWriter {
    pub fn push(&mut self, bit: bool) {
        self.current = (self.current << 1) | bit as u8;
        self.filled += 1;
        if self.filled == 8 {
            self.bytes.push(self.current);
            self.current = 0;
            self.filled = 0;
        }
    }

    pub fn push_bits(&mut self, code: u64, len: u32) {
        for i in (0..len).rev() {
            self.push((code >> i) & 1 == 1);
        }
    }

    /// Pads the last byte with zeros and returns the bytes.
    pub fn finish(mut self) -> Vec<u8> {
        while self.filled != 0 {
            self.push(false);
        }
        self.bytes
    }
}

/// Reads bits most significant first; past the end it returns zeros.
pub struct BitReader<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> BitReader<'a> {
    pub fn new(bytes: &'a [u8]) -> Self {
        BitReader { bytes, pos: 0 }
    }

    pub fn bit(&mut self) -> bool {
        let b = self
            .bytes
            .get(self.pos / 8)
            .is_some_and(|byte| (byte >> (7 - self.pos % 8)) & 1 == 1);
        self.pos += 1;
        b
    }
}

/// Huffman code lengths from symbol counts (symbols with count 0 get length 0).
pub fn huffman_lengths(counts: &[u64]) -> Vec<u32> {
    let mut parent: Vec<usize> = Vec::new();
    let mut heap = BinaryHeap::new();
    for (s, &c) in counts.iter().enumerate() {
        if c > 0 {
            heap.push(Reverse((c, parent.len(), s)));
            parent.push(usize::MAX);
        }
    }
    let leaves: Vec<usize> = (0..counts.len()).filter(|&s| counts[s] > 0).collect();
    if leaves.len() == 1 {
        let mut lengths = vec![0; counts.len()];
        lengths[leaves[0]] = 1;
        return lengths;
    }
    while heap.len() > 1 {
        let Reverse((c1, n1, _)) = heap.pop().unwrap();
        let Reverse((c2, n2, _)) = heap.pop().unwrap();
        let node = parent.len();
        parent.push(usize::MAX);
        parent[n1] = node;
        parent[n2] = node;
        heap.push(Reverse((c1 + c2, node, usize::MAX)));
    }
    let mut lengths = vec![0; counts.len()];
    for (leaf_node, &s) in leaves.iter().enumerate() {
        let (mut node, mut depth) = (leaf_node, 0);
        while parent[node] != usize::MAX {
            node = parent[node];
            depth += 1;
        }
        lengths[s] = depth;
    }
    lengths
}

/// A canonical Huffman code: codes are assigned in order of (length, symbol).
pub struct Huffman {
    lengths: Vec<u32>,
    codes: Vec<u64>,
    sorted: Vec<usize>,      // symbols in canonical order
    first_code: Vec<u64>,    // first code of each length
    first_index: Vec<usize>, // index in `sorted` of the first symbol of each length
    count: Vec<usize>,       // number of symbols of each length
}

impl Huffman {
    pub fn from_counts(counts: &[u64]) -> Self {
        let lengths = huffman_lengths(counts);
        let max_len = *lengths.iter().max().unwrap() as usize;
        let mut sorted: Vec<usize> = (0..counts.len()).filter(|&s| lengths[s] > 0).collect();
        sorted.sort_by_key(|&s| (lengths[s], s));
        let mut codes = vec![0; counts.len()];
        let (mut first_code, mut first_index, mut count) = (
            vec![0; max_len + 1],
            vec![0; max_len + 1],
            vec![0; max_len + 1],
        );
        let (mut code, mut prev_len) = (0u64, 0u32);
        for (i, &s) in sorted.iter().enumerate() {
            let len = lengths[s];
            code <<= len - prev_len;
            if count[len as usize] == 0 {
                first_code[len as usize] = code;
                first_index[len as usize] = i;
            }
            count[len as usize] += 1;
            codes[s] = code;
            code += 1;
            prev_len = len;
        }
        Huffman {
            lengths,
            codes,
            sorted,
            first_code,
            first_index,
            count,
        }
    }

    pub fn lengths(&self) -> &[u32] {
        &self.lengths
    }

    pub fn encode(&self, data: &[usize]) -> (Vec<u8>, u64) {
        let mut w = BitWriter::default();
        let mut bits = 0;
        for &s in data {
            w.push_bits(self.codes[s], self.lengths[s]);
            bits += self.lengths[s] as u64;
        }
        (w.finish(), bits)
    }

    pub fn decode(&self, bytes: &[u8], n: usize) -> Vec<usize> {
        let mut r = BitReader::new(bytes);
        let mut out = Vec::with_capacity(n);
        for _ in 0..n {
            let (mut code, mut len) = (0u64, 0usize);
            loop {
                code = (code << 1) | r.bit() as u64;
                len += 1;
                if self.count[len] > 0
                    && code >= self.first_code[len]
                    && code - self.first_code[len] < self.count[len] as u64
                {
                    out.push(
                        self.sorted[self.first_index[len] + (code - self.first_code[len]) as usize],
                    );
                    break;
                }
            }
        }
        out
    }
}

/// Adaptive frequency counts over an alphabet: P(s) = freq[s] / total, updated after each symbol.
#[derive(Clone)]
pub struct AdaptiveModel {
    freq: Vec<u32>,
    total: u32,
}

impl AdaptiveModel {
    const INCREMENT: u32 = 24;
    const LIMIT: u32 = 1 << 16;

    pub fn new(alphabet: usize) -> Self {
        AdaptiveModel {
            freq: vec![1; alphabet],
            total: alphabet as u32,
        }
    }

    /// (cumulative frequency below s, frequency of s, total)
    fn range(&self, s: usize) -> (u32, u32, u32) {
        (self.freq[..s].iter().sum(), self.freq[s], self.total)
    }

    pub fn probability(&self, s: usize) -> f64 {
        self.freq[s] as f64 / self.total as f64
    }

    pub fn update(&mut self, s: usize) {
        self.freq[s] += Self::INCREMENT;
        self.total += Self::INCREMENT;
        if self.total > Self::LIMIT {
            // halve the counts so the model keeps adapting and the total stays small
            self.freq.iter_mut().for_each(|f| *f = f.div_ceil(2));
            self.total = self.freq.iter().sum();
        }
    }
}

const TOP: u64 = (1 << 32) - 1;
const HALF: u64 = 1 << 31;
const QUARTER: u64 = 1 << 30;

/// Integer arithmetic coder in the style of Witten, Neal and Cleary (1987), 32-bit precision.
pub struct ArithmeticEncoder {
    low: u64,
    high: u64,
    pending: u64,
    out: BitWriter,
}

impl Default for ArithmeticEncoder {
    fn default() -> Self {
        ArithmeticEncoder {
            low: 0,
            high: TOP,
            pending: 0,
            out: BitWriter::default(),
        }
    }
}

impl ArithmeticEncoder {
    fn emit(&mut self, bit: bool) {
        self.out.push(bit);
        for _ in 0..self.pending {
            self.out.push(!bit);
        }
        self.pending = 0;
    }

    /// Narrows the interval to the symbol's slice [cum, cum + freq) of [0, total).
    pub fn encode(&mut self, cum: u32, freq: u32, total: u32) {
        let range = self.high - self.low + 1;
        self.high = self.low + range * (cum + freq) as u64 / total as u64 - 1;
        self.low += range * cum as u64 / total as u64;
        loop {
            if self.high < HALF {
                self.emit(false);
            } else if self.low >= HALF {
                self.emit(true);
                self.low -= HALF;
                self.high -= HALF;
            } else if self.low >= QUARTER && self.high < 3 * QUARTER {
                self.pending += 1; // the next bit is not known yet: remember to emit its opposite
                self.low -= QUARTER;
                self.high -= QUARTER;
            } else {
                break;
            }
            self.low <<= 1;
            self.high = (self.high << 1) | 1;
        }
    }

    pub fn finish(mut self) -> Vec<u8> {
        self.pending += 1;
        let bit = self.low >= QUARTER;
        self.emit(bit);
        self.out.finish()
    }
}

pub struct ArithmeticDecoder<'a> {
    low: u64,
    high: u64,
    value: u64,
    input: BitReader<'a>,
}

impl<'a> ArithmeticDecoder<'a> {
    pub fn new(bytes: &'a [u8]) -> Self {
        let mut input = BitReader::new(bytes);
        let value = (0..32).fold(0u64, |v, _| (v << 1) | input.bit() as u64);
        ArithmeticDecoder {
            low: 0,
            high: TOP,
            value,
            input,
        }
    }

    /// Decodes one symbol under `model` (without updating it).
    pub fn decode(&mut self, model: &AdaptiveModel) -> usize {
        let range = self.high - self.low + 1;
        let target = (((self.value - self.low + 1) * model.total as u64 - 1) / range) as u32;
        let (mut s, mut cum) = (0, 0);
        while cum + model.freq[s] <= target {
            cum += model.freq[s];
            s += 1;
        }
        let (freq, total) = (model.freq[s] as u64, model.total as u64);
        self.high = self.low + range * (cum as u64 + freq) / total - 1;
        self.low += range * cum as u64 / total;
        loop {
            if self.high < HALF {
            } else if self.low >= HALF {
                self.low -= HALF;
                self.high -= HALF;
                self.value -= HALF;
            } else if self.low >= QUARTER && self.high < 3 * QUARTER {
                self.low -= QUARTER;
                self.high -= QUARTER;
                self.value -= QUARTER;
            } else {
                break;
            }
            self.low <<= 1;
            self.high = (self.high << 1) | 1;
            self.value = (self.value << 1) | self.input.bit() as u64;
        }
        s
    }
}

/// Compresses symbols with one adaptive model per context of the previous `order` symbols
/// (order 0 or 1). Returns the bytes and the ideal code length, sum of -log2 P, in bits.
pub fn compress(data: &[usize], alphabet: usize, order: usize) -> (Vec<u8>, f64) {
    let contexts = if order == 0 { 1 } else { alphabet };
    let mut models = vec![AdaptiveModel::new(alphabet); contexts];
    let mut enc = ArithmeticEncoder::default();
    let mut ideal = 0.0;
    let mut prev = 0;
    for &s in data {
        let m = &mut models[if order == 0 { 0 } else { prev }];
        let (cum, freq, total) = m.range(s);
        ideal -= m.probability(s).log2();
        enc.encode(cum, freq, total);
        m.update(s);
        prev = s;
    }
    (enc.finish(), ideal)
}

pub fn decompress(bytes: &[u8], n: usize, alphabet: usize, order: usize) -> Vec<usize> {
    let contexts = if order == 0 { 1 } else { alphabet };
    let mut models = vec![AdaptiveModel::new(alphabet); contexts];
    let mut dec = ArithmeticDecoder::new(bytes);
    let mut out = Vec::with_capacity(n);
    let mut prev = 0;
    for _ in 0..n {
        let m = &mut models[if order == 0 { 0 } else { prev }];
        let s = dec.decode(m);
        m.update(s);
        out.push(s);
        prev = s;
    }
    out
}

/// Samples n steps of a Markov chain with transition matrix `p` (rows sum to 1), starting in state 0.
pub fn markov_chain(p: &[Vec<f64>], n: usize, rng: &mut prob::Rng) -> Vec<usize> {
    let mut out = Vec::with_capacity(n);
    let mut s = 0;
    for _ in 0..n {
        out.push(s);
        let u = rng.uniform();
        let mut acc = 0.0;
        let row = &p[s];
        s = row.len() - 1;
        for (j, &pj) in row.iter().enumerate() {
            acc += pj;
            if u < acc {
                s = j;
                break;
            }
        }
    }
    out
}
```

The five tests in the same file check that:

- entropy, cross-entropy and KL match hand-computed values (1.75, 2 and 0.25 bits for p = (1/2, 1/4, 1/8, 1/8) against the uniform distribution), and that KL is asymmetric and zero for identical arguments;
- Huffman gives lengths (1, 2, 3, 3) for counts (8, 4, 2, 2), gives length 0 to an unused symbol, and its lengths satisfy Kraft with equality;
- Huffman and arithmetic coding of Markov data decode back exactly, at orders 0 and 1;
- the arithmetic coder's output never falls short of the model's ideal length Σ −log₂ P and exceeds it by at most 0.01% plus 16 bits;
- a one-symbol alphabet and a 256-symbol byte alphabet work.

`cargo test --release` passes all five, and so does a debug build, whose overflow checks guard the integer arithmetic. `cargo clippy --all-targets` reports nothing.

`src/main.rs` codes 10 million symbols from the Markov chain of the Python layer, checks every round trip, and times each coder:

```rust
use std::time::Instant;

use infotheory::{Huffman, compress, decompress, entropy, markov_chain};

fn main() {
    let p = vec![
        vec![0.90, 0.05, 0.03, 0.02],
        vec![0.10, 0.80, 0.05, 0.05],
        vec![0.05, 0.05, 0.85, 0.05],
        vec![0.20, 0.10, 0.10, 0.60],
    ];
    let n = 10_000_000;
    let mut rng = prob::Rng::seed(10);
    let data = markov_chain(&p, n, &mut rng);

    // empirical entropies: order 0 from symbol counts, order 1 from pair counts
    let mut counts = [0u64; 4];
    let mut pairs = [[0u64; 4]; 4];
    data.iter().for_each(|&s| counts[s] += 1);
    data.windows(2).for_each(|w| pairs[w[0]][w[1]] += 1);
    let marginal: Vec<f64> = counts.iter().map(|&c| c as f64 / n as f64).collect();
    let pair_total = (n - 1) as f64;
    let cond: f64 = pairs
        .iter()
        .map(|row| {
            let r: u64 = row.iter().sum();
            let probs: Vec<f64> = row.iter().map(|&c| c as f64 / r as f64).collect();
            r as f64 / pair_total * entropy(&probs)
        })
        .sum();
    println!("{n} symbols from the 4-state Markov chain of the Python layer (bits per symbol)");
    println!(
        "   empirical order-0 entropy H(X)            {:.4}",
        entropy(&marginal)
    );
    println!("   empirical order-1 entropy H(X_t | X_t-1)  {cond:.4}");

    let h = Huffman::from_counts(&counts);
    let t0 = Instant::now();
    let (bytes, _) = h.encode(&data);
    let enc = t0.elapsed().as_secs_f64();
    let t0 = Instant::now();
    let back = h.decode(&bytes, n);
    let dec = t0.elapsed().as_secs_f64();
    assert_eq!(back, data);
    println!("   coder                       bits/symbol   encode       decode       (lengths)");
    println!(
        "   Huffman, order 0            {:11.4}   {:5.1} Msym/s   {:5.1} Msym/s   {:?}",
        8.0 * bytes.len() as f64 / n as f64,
        n as f64 / enc / 1e6,
        n as f64 / dec / 1e6,
        h.lengths()
    );
    for order in [0, 1] {
        let t0 = Instant::now();
        let (bytes, ideal) = compress(&data, 4, order);
        let enc = t0.elapsed().as_secs_f64();
        let t0 = Instant::now();
        let back = decompress(&bytes, n, 4, order);
        let dec = t0.elapsed().as_secs_f64();
        assert_eq!(back, data);
        println!(
            "   arithmetic, adaptive order {order} {:11.4}   {:5.1} Msym/s   {:5.1} Msym/s   (ideal {:.4}; output exceeds it by {:.1} bits in total)",
            8.0 * bytes.len() as f64 / n as f64,
            n as f64 / enc / 1e6,
            n as f64 / dec / 1e6,
            ideal / n as f64,
            8.0 * bytes.len() as f64 - ideal
        );
    }
}
```

Output of `cargo run --release`:

```text
10000000 symbols from the 4-state Markov chain of the Python layer (bits per symbol)
   empirical order-0 entropy H(X)            1.7542
   empirical order-1 entropy H(X_t | X_t-1)  0.8307
   coder                       bits/symbol   encode       decode       (lengths)
   Huffman, order 0                 1.8105   266.9 Msym/s   146.8 Msym/s   [1, 3, 2, 3]
   arithmetic, adaptive order 0      1.7515    36.8 Msym/s    42.6 Msym/s   (ideal 1.7515; output exceeds it by 3.0 bits in total)
   arithmetic, adaptive order 1      0.8313    47.4 Msym/s    50.0 Msym/s   (ideal 0.8313; output exceeds it by 5.4 bits in total)
```

The sizes are identical in every run. Over seven runs, Huffman encoded 216 to 292 million symbols per second and decoded 105 to 144 million; the order-0 arithmetic coder encoded 34 to 38 million and decoded 35 to 44 million; the order-1 coder encoded 39 to 49 million and decoded 46 to 51 million.

**Reading it.** The arithmetic coder delivers what the theory promises: its output exceeds the model's ideal code length by 3.0 and 5.4 bits in total over 10 million symbols. With one model per previous symbol it spends 0.8313 bits per symbol, within 0.001 of the empirical order-1 entropy of the data and less than half of Huffman's 1.8105. The order-0 arithmetic coder, at 1.7515, beats the empirical order-0 entropy, 1.7542, which looks impossible. It is not: halving the counts makes the model forget, so it tracks the recent symbols and exploits a little of the chain's stickiness, which a static order-0 code cannot. The price of arithmetic coding is speed. It does a division and a scan of the cumulative counts for every symbol, while Huffman emits a precomputed codeword, so Huffman encodes 5 to 8 times faster and decodes 2 to 4 times faster. Production coders close most of the gap with table-driven variants such as range coders and asymmetric numeral systems (Duda, 2009).

## [L5] Architecture: information theory in production

### Reporting a language model's loss

A language model's training loss is its cross-entropy per token, in nats. Three conversions turn it into the numbers people report:

| Quantity | Formula | Meaning |
| --- | --- | --- |
| Bits per token | loss / ln 2 | the code length per token if the model drove an arithmetic coder |
| Perplexity | e^loss = 2^(bits per token) | the effective number of equally likely choices at each step |
| Bits per byte | total loss in nats / (ln 2 × total bytes of text) | a tokenizer-independent comparison |

Perplexity and loss per token cannot be compared across models with different tokenizers: a tokenizer with longer tokens has fewer, harder predictions per text. Bits per byte (or per character) charges every model for the same text and is the fair comparison; The Pile benchmark, for example, reports it. Shannon (1951) estimated, from human guessing experiments, that printed English carries between about 0.6 and 1.3 bits per character, still a useful reference point for any model of English text.

### Prediction is compression

The source coding theorem makes a predictor and a compressor the same object: drive an arithmetic coder with the model's next-symbol probabilities and the file shrinks to the model's cross-entropy on it, within a couple of bytes. Section 1 of the script below makes that concrete on a megabyte of Python source code. Adaptive context models improve from 4.7 bits per byte with no context to 2.2 with three bytes of context, and then worsen, because four-byte contexts are seen too rarely for their counts to be learned. lzma, at 1.57, wins by matching long repeated strings, a form of prediction the simple models lack. Delétang et al. (2024) pushed the equivalence to foundation models. Chinchilla 70B, used as the predictor in an arithmetic coder, compressed ImageNet image patches to 43.4% of their size and LibriSpeech audio to 16.4%, beating PNG (58.5%) and FLAC (30.3%), although it was trained mainly on text.

### Temperature

Sampling divides the logits by a temperature T before the softmax. T = 1 samples from the model's distribution, T → 0 approaches always picking the most likely token, and large T approaches the uniform distribution. Section 2 shows how strongly T moves the entropy of a Zipf-shaped next-token distribution over 50 tokens: 0.48 bits at T = 0.25, 4.61 at T = 1, 5.44 at T = 2, against 5.64 for uniform. Temperature trades diversity for reliability at generation time. It also appears in training: knowledge distillation and contrastive losses divide logits by T to control how soft the targets are.

### Label smoothing

With one-hot targets, the cross-entropy keeps falling as the logit of the correct class grows, so a model that fits its training set is pushed toward infinite logits and overconfidence. *Label smoothing* (Szegedy et al., 2016) replaces the target with 1 − ε on the correct class plus ε/K spread over all K classes. The loss is then minimized by predicting exactly that smoothed target, which caps the logit gap at a finite value: 4.51 nats for ε = 0.1 and K = 10, as section 3 computes. The minimum loss becomes the entropy of the smoothed target, 0.50 nats, not 0. Label smoothing often improves accuracy and calibration, but it erases information about which wrong classes are similar, and teachers trained with it make worse distillation targets (Müller, Kornblith and Hinton, 2019).

### KL divergence as a training term

- *Knowledge distillation* (Hinton, Vinyals and Dean, 2015) trains a small student to match a large teacher's softened probabilities by minimizing a cross-entropy, equivalently a KL divergence, at a raised temperature T. The soft-target term is multiplied by T² to keep its gradients on the same scale as those of the ordinary loss.
- *RLHF.* The reinforcement-learning stage of InstructGPT (Ouyang et al., 2022) maximizes a learned reward minus a penalty β · KL(π ‖ πref), which keeps the tuned policy close to the supervised model so that it cannot exploit the reward model's blind spots. Direct preference optimization (Rafailov et al., 2023) starts from the same KL-regularized objective and solves it in closed form.
- *Variational autoencoders* (Kingma and Welling, 2014) maximize the ELBO of the L4 layer: a reconstruction term minus KL(q(z | x) ‖ p(z)), which keeps the encoder's codes close to the prior so that sampling from the prior produces sensible outputs.

The direction of the KL matters in each case. The forward KL of distillation and maximum likelihood is mass-covering; the reverse KL of variational methods is mode-seeking.

### Contrastive learning and InfoNCE

Contrastive methods learn representations by telling a matching pair apart from mismatched ones. *InfoNCE* (van den Oord, Li and Vinyals, 2018) scores each of N candidates with a critic f(x, y) and takes the cross-entropy of picking the true partner. It is a softmax classification loss with N classes, and log N minus that loss is a lower bound on the mutual information I(X; Y). CLIP (Radford et al., 2021) trains image and text encoders with a symmetric version over batches of 32,768 image–caption pairs. The bound has a ceiling: it can never exceed log N (Poole et al., 2019; McAllester and Stratos, 2020). Section 4 shows the ceiling with the best possible critic. The true mutual information is 3.11 nats, but a batch of 16 can certify at most log 16 = 2.77 and delivers 2.28, and only batches of hundreds come close. Large batches in contrastive learning are therefore not only a speed trick; they set how much dependence the loss can see.

### Numerical practice

Compute log-probabilities with the log-sum-exp trick, log Σ e^zᵢ = m + log Σ e^(zᵢ − m) with m = max zᵢ, and use loss functions that take logits (such as PyTorch's `cross_entropy` and `binary_cross_entropy_with_logits`) rather than computing a softmax and then its logarithm, which underflows for confident predictions. Accumulate losses in 32-bit floats even in mixed-precision training, because a sum of many small log-probabilities loses precision quickly in 16 bits.

```python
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
```

Output:

```text
1. Compressing 1,000,000 bytes of Python source (bits per byte; raw text is 8)
   adaptive order-k model, add-alpha counts:
   order 0   4.671   (best alpha of 0.01, 0.05, 0.2: 0.05)
   order 1   3.524   (best alpha of 0.01, 0.05, 0.2: 0.05)
   order 2   2.602   (best alpha of 0.01, 0.05, 0.2: 0.01)
   order 3   2.211   (best alpha of 0.01, 0.05, 0.2: 0.01)
   order 4   2.341   (best alpha of 0.01, 0.05, 0.2: 0.01)
   zlib level 9   1.859
   bz2 level 9    1.571
   lzma preset 9  1.565

2. Softmax(logits / T) for Zipf-shaped logits over 50 tokens
   T       entropy (bits)   P(top token)   perplexity 2^H
   0.25            0.4815         0.9239             1.40
   0.50            2.1921         0.6153             4.57
   1.00            4.6125         0.2223            24.46
   2.00            5.4398         0.0784            43.40
   4.00            5.6013         0.0409            48.55
   (uniform over 50 tokens: 5.6439 bits)

3. Label smoothing with 10 classes: target (1 - eps) on the true class, eps / K spread over all
   eps     minimum loss (nats)   best P(true class)   logit gap true vs other
   0.00                 0.0000               1.0000         inf
   0.05                 0.2824               0.9550      5.2523
   0.10                 0.5003               0.9100      4.5109
   0.20                 0.8669               0.8200      3.7136

4. InfoNCE with the optimal critic, bivariate Gaussian with rho = 0.999: true I = 3.1076 nats
   batch N    log N     InfoNCE estimate (mean of 200 batches)
         4    1.386    1.2741
        16    2.773    2.2775
        64    4.159    2.8457
       256    5.545    3.0338
     1,024    6.931    3.0829
```

## Summary

- The surprise of an outcome with probability p is −log p; entropy is the average surprise. It is zero for a certain outcome, log K for K equally likely outcomes, and it is the smallest average code length any lossless code can achieve.
- Cross-entropy H(p, q) is the average surprise when data from p are scored by a model q. It exceeds H(p) by KL(p‖q) ≥ 0, the price in bits of the wrong model. KL is asymmetric and not a distance.
- Log loss is cross-entropy, so training a classifier with it is maximum likelihood. It is a strictly proper scoring rule: only the true probabilities minimize it, and confident mistakes cost the most.
- Conditional entropy measures what is left to predict; mutual information measures what one variable tells about another. A classifier's expected loss is H(Y | X), which no model can remove, plus the KL between the true and predicted conditionals, which a better model can.
- For sources with memory the entropy rate, not the entropy of single symbols, is the limit: 0.83 rather than 1.75 bits for the Markov chain of the chapter. Arithmetic coding reaches any model's cross-entropy within a few bits, which makes prediction and compression the same problem.
- Gibbs' inequality, the Kraft inequality, the source coding theorem, the chain rules, the data processing inequality and Fano's inequality form the core theory. Maximum entropy yields exponential families, and maximum likelihood is forward-KL minimization.
- In practice, information theory sets how losses are reported (nats, bits per byte, perplexity), shapes training (label smoothing, temperature, distillation, KL penalties, the ELBO) and limits contrastive learning, whose InfoNCE bound can never exceed log N.

## Cheat sheet

| Quantity | Formula | Notes |
| --- | --- | --- |
| Surprise | −log p(x) | bits with log₂, nats with ln; 1 nat = 1.443 bits |
| Entropy | H(X) = −Σ p log p | 0 ≤ H ≤ log K; maximal for the uniform distribution |
| Cross-entropy | H(p, q) = −Σ p log q | = H(p) + KL(p‖q); log loss on a dataset |
| KL divergence | KL(p‖q) = Σ p log(p/q) | ≥ 0, zero only at q = p; asymmetric; infinite if q = 0 where p > 0 |
| Conditional entropy | H(Y \| X) = H(X, Y) − H(X) | ≤ H(Y): conditioning reduces entropy on average |
| Mutual information | I(X; Y) = H(Y) − H(Y \| X) = KL(p(x, y)‖p(x)p(y)) | symmetric, ≥ 0, zero iff independent; Gaussian: −½ ln(1 − ρ²) |
| Entropy rate (Markov) | Σᵢ πᵢ H(Pᵢ) | the compression limit for a source with memory |
| Kraft inequality | Σ 2^(−ℓᵢ) ≤ 1 | necessary and sufficient for prefix-code lengths |
| Source coding | H ≤ L < H + 1 | Huffman is optimal among prefix codes; arithmetic coding reaches −log₂ P(sequence) + 2 bits |
| Data processing | X → Y → Z implies I(X; Z) ≤ I(X; Y) | processing cannot create information |
| Fano | Pₑ ≥ (H(X \| Y) − 1)/log₂ K | uncertain labels bound accuracy |
| Maximum entropy | p(x) ∝ exp(Σ λⱼ fⱼ(x)) | Gaussian for fixed variance; softmax for fixed feature expectations |
| Maximum likelihood | argmin KL(pdata‖pθ) | the same as minimizing cross-entropy |
| Loss floor | E\[−log q(Y \| X)\] = H(Y \| X) + E KL(p‖q) | aleatoric plus reducible |
| Perplexity | e^(loss in nats) | compare across tokenizers with bits per byte instead |
| Label smoothing | target (1 − ε) + ε/K | finite optimal logit gap; minimum loss = entropy of the target |
| InfoNCE | I(X; Y) ≥ log N − loss | never certifies more than log N |

## Exercises

1. **L2.** A loaded die shows 6 with probability 1/2 and each other face with probability 1/10. Compute its entropy in bits and compare it with a fair die.
2. **L2.** A classifier predicts (0.6, 0.3, 0.1) and the true class is the third. Compute the loss in nats and in bits. If the true class distribution for inputs like this one is (0.5, 0.3, 0.2), which prediction minimizes the expected loss, and what is that minimum?
3. **L2.** For p = (1/2, 1/2) and q = (0.9, 0.1), compute KL(p‖q) and KL(q‖p) in bits.
4. **L3.** Show that I(X; Y) = H(X) + H(Y) − H(X, Y).
5. **L3.** X is a fair bit and Y equals X except that it is flipped with probability 0.1. Compute H(Y | X) and I(X; Y).
6. **L3.** Build a Huffman code for (0.4, 0.3, 0.2, 0.1). Compare its average length with the entropy.
7. **L3.** Why does the histogram estimator report positive mutual information for independent variables, and what happens as the sample grows?
8. **L4.** Prove H(X) ≤ log K from Gibbs' inequality.
9. **L4.** Use the data processing inequality to show I(X; f(Y)) ≤ I(X; Y) for any function f. When does equality hold?
10. **L4.** Find the maximum-entropy distribution on {0, 1, 2, …} with mean μ.
11. **L4.** Extend the Rust `compress` to order 2, one model per pair of previous symbols, and predict, before running it, how it compares with order 1 on the Markov chain.
12. **L5.** A language model has a validation loss of 2.1 nats per token, and its tokenizer averages 3.8 bytes per token. Compute its perplexity and its bits per byte.
13. **L5.** A contrastive model is trained with InfoNCE at batch size 256. What is the most mutual information its loss can certify, and why?
14. **L5.** With label smoothing ε = 0.1 over 1,000 classes, what logit gap between the true class and any other class minimizes the loss?

**Answer sketches.**

1. H = ½ log₂ 2 + 5 · (1/10) log₂ 10 = 0.5 + 1.661 = 2.161 bits, against 2.585 for a fair die: the loading makes rolls more predictable.
2. −ln 0.1 = 2.303 nats = 3.322 bits. The expected loss is the cross-entropy between (0.5, 0.3, 0.2) and the prediction, minimized by predicting (0.5, 0.3, 0.2) itself, with minimum equal to its entropy, 1.030 nats.
3. KL(p‖q) = ½ log₂(0.5/0.9) + ½ log₂(0.5/0.1) = 0.737 bits; KL(q‖p) = 0.9 log₂ 1.8 + 0.1 log₂ 0.2 = 0.531 bits.
4. I(X; Y) = H(Y) − H(Y | X), and the chain rule gives H(Y | X) = H(X, Y) − H(X).
5. Given X, Y is a coin with flip probability 0.1, so H(Y | X) = Hb(0.1) = 0.469 bits. Y is a fair bit, so I(X; Y) = 1 − 0.469 = 0.531 bits.
6. Merge 0.1 and 0.2 into 0.3, then the two 0.3s into 0.6, then 0.6 with 0.4. The lengths are 1, 2, 3, 3, with average 0.4 + 0.6 + 0.6 + 0.3 = 1.9 bits, against an entropy of 1.846 bits.
7. A finite sample's empirical joint distribution never factorizes exactly, and the plug-in estimate turns every chance fluctuation into apparent dependence. The bias grows with the number of cells and shrinks like 1/n: 0.66 nats at 200 samples and 0.008 at 20,000 in the Python layer.
8. KL(p ‖ uniform) = Σ p log(p K) = log K − H(p) ≥ 0.
9. X → Y → f(Y) is a Markov chain, since f(Y) depends on X only through Y. Equality holds when f(Y) is sufficient for X, for example when f is invertible.
10. The Lagrangian gives p(k) ∝ e^(λk), a geometric distribution p(k) = (1 − r)rᵏ. Its mean r/(1 − r) = μ gives r = μ/(1 + μ).
11. The chain is first-order, so the extra context carries no further information about the next symbol. Order 2 should match order 1 up to the small cost of learning 16 models instead of 4, which shows up as a slightly higher cost per symbol.
12. Perplexity e^2.1 = 8.17. Bits per byte: 2.1/(ln 2 × 3.8) = 0.797.
13. log 256 = 5.55 nats. The InfoNCE loss is the cross-entropy of a 256-way classification and is at least 0, so log N − loss cannot exceed log N, whatever the true mutual information.
14. The loss is minimized by the target itself: 0.9001 on the true class and 0.0001 on each other. The logit gap is ln(0.9001/0.0001) = ln 9,001 ≈ 9.11.

## Interview questions

**L2. What is entropy?** The expected surprise −E\[log p(X)\] of a random variable: the average number of bits needed to describe its outcome with the best code. It is zero for a certain outcome and maximal, log K, for K equally likely ones.

**L2. Why train classifiers with cross-entropy rather than squared error?** It is the negative log-likelihood of a categorical model, so minimizing it is maximum likelihood, and it is a strictly proper scoring rule. With a softmax output its gradient with respect to the logits is simply the prediction minus the one-hot target, which does not vanish when the model is confidently wrong, unlike squared error on probabilities.

**L2. Is KL divergence a distance?** No. It is not symmetric, does not satisfy the triangle inequality, and can be infinite. It is a divergence: non-negative and zero only for identical distributions.

**L3. How does mutual information differ from correlation?** Correlation measures linear dependence and can be zero for strongly dependent variables, such as Y = X² with symmetric X. Mutual information is zero only under independence and captures any kind of dependence, but it is much harder to estimate.

**L3. A validation loss plateaus at 0.5 nats. What could that mean?** Either the model has reached the label noise floor H(Y | X), in which case no model can do better, or it is underfitting, overfitting or limited by its features. Comparing with the training loss, a larger model and the agreement between annotators helps tell these apart.

**L4. State the source coding theorem.** The expected length of any uniquely decodable code is at least the entropy, and codes exist within one bit of it; coding long blocks, or using arithmetic coding, brings the cost per symbol arbitrarily close to the entropy (the entropy rate for sources with memory).

**L4. What does the data processing inequality say about deep networks?** Each layer is a function of the previous one, so the information about the input can only decrease along the network. A good representation keeps the information about the target and discards the rest.

**L4. Why does maximum entropy lead to exponential families?** Maximizing entropy subject to expectation constraints gives p ∝ exp(Σ λⱼ fⱼ) from the Lagrangian, and Gibbs' inequality shows it beats every other feasible distribution: H(q) = H(p) − KL(q‖p).

**L5. Why report bits per byte rather than perplexity?** Perplexity per token depends on the tokenizer, because longer tokens make fewer, harder predictions. Bits per byte charges every model for the same text.

**L5. What does the KL penalty in RLHF do?** It keeps the fine-tuned policy close to the reference model, so it cannot drift into text that exploits weaknesses of the reward model, and it preserves the fluency learned in pretraining.

**L5. Why do contrastive methods need large batches?** InfoNCE with N candidates bounds the mutual information by log N, so small batches cap how much dependence the loss can reward. Larger batches also supply harder negatives.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Christopher Olah, ["Visual Information Theory"](https://colah.github.io/posts/2015-09-Visual-Information/) (2015) | Entropy, cross-entropy and KL drawn as pictures |
| L3–L4 | Thomas Cover and Joy Thomas, [*Elements of Information Theory*](https://search.worldcat.org/title/Elements-of-information-theory/oclc/59879802), 2nd ed. (Wiley, 2006) | The standard graduate text: coding, chain rules, maximum entropy, typicality |
| L3–L5 | David MacKay, [*Information Theory, Inference, and Learning Algorithms*](https://www.cambridge.org/0521642981) (Cambridge University Press, 2003) | Information theory and machine learning taught together, with compression and inference side by side |
| L4 | Claude Shannon, ["A Mathematical Theory of Communication"](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf) (1948) | The founding paper, still readable |
| L5 | Grégoire Delétang et al., ["Language Modeling Is Compression"](https://arxiv.org/abs/2309.10668) (2024) | Large language models as general-purpose compressors |
| L5 | Geoffrey Hinton, Oriol Vinyals and Jeff Dean, ["Distilling the Knowledge in a Neural Network"](https://arxiv.org/abs/1503.02531) (2015) | Soft targets, temperature and the T² factor |
| L5 | Aaron van den Oord, Yazhe Li and Oriol Vinyals, ["Representation Learning with Contrastive Predictive Coding"](https://arxiv.org/abs/1807.03748) (2018) | The paper that introduced InfoNCE |
| L5 | Ben Poole et al., ["On Variational Bounds of Mutual Information"](https://arxiv.org/abs/1905.06922) (2019) | Why mutual-information estimators are biased or capped, and the trade-offs between them |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.9 Optimization](09-optimization.md) · [1.11 High-dimensional geometry →](11-high-dimensional-geometry.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
