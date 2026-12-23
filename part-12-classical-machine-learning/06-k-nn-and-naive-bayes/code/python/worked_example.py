"""The chapter's worked example by hand: k-NN with and without scaling, Gaussian
naive Bayes on the same six fruits, and multinomial naive Bayes on five short messages."""

from fractions import Fraction
from math import exp, log, pi, sqrt

import numpy as np

# Six fruits: width in cm, weight in g.
X = np.array(
    [[7.0, 150.0], [7.4, 170.0], [6.8, 140.0], [6.0, 175.0], [6.2, 190.0], [5.8, 165.0]]
)
y = np.array(["apple", "apple", "apple", "pear", "pear", "pear"])
names = ["A1", "A2", "A3", "P1", "P2", "P3"]
q = np.array([6.9, 168.0])

print("Step 1: k-NN on raw features, query width 6.9 cm, weight 168 g")
d_raw = np.sqrt(((X - q) ** 2).sum(axis=1))
for i in np.argsort(d_raw):
    print(f"  {names[i]}  {y[i]:5}  distance {d_raw[i]:7.3f}")
for k in (1, 3):
    near = y[np.argsort(d_raw)[:k]]
    labels, votes = np.unique(near, return_counts=True)
    print(f"  {k}-NN votes: {dict(zip(labels.tolist(), votes.tolist(), strict=True))}")

print("\nStep 2: the same after standardizing each feature (training mean and sd)")
mu, sd = X.mean(axis=0), X.std(axis=0)
print(f"  mean {mu[0]:.4f} cm, {mu[1]:.1f} g; sd {sd[0]:.4f} cm, {sd[1]:.4f} g")
Z, qz = (X - mu) / sd, (q - mu) / sd
d_std = np.sqrt(((Z - qz) ** 2).sum(axis=1))
for i in np.argsort(d_std):
    print(f"  {names[i]}  {y[i]:5}  distance {d_std[i]:7.3f}")
for k in (1, 3):
    near = y[np.argsort(d_std)[:k]]
    labels, votes = np.unique(near, return_counts=True)
    print(f"  {k}-NN votes: {dict(zip(labels.tolist(), votes.tolist(), strict=True))}")

print("\nStep 3: Gaussian naive Bayes on the raw features")
log_joint = {}
for c in ("apple", "pear"):
    rows = X[y == c]
    m, v = rows.mean(axis=0), rows.var(axis=0)  # maximum-likelihood variance
    terms = [
        -0.5 * log(2 * pi * v[j]) - (q[j] - m[j]) ** 2 / (2 * v[j]) for j in range(2)
    ]
    log_joint[c] = log(0.5) + sum(terms)
    print(
        f"  {c}: means {m[0]:.4f} cm, {m[1]:.4f} g; variances {v[0]:.6f}, {v[1]:.4f}; "
        f"log p(width|c) {terms[0]:.4f}, log p(weight|c) {terms[1]:.4f}, "
        f"log p(c) + sum {log_joint[c]:.4f}"
    )
top = max(log_joint.values())
norm = top + log(sum(exp(v - top) for v in log_joint.values()))
for c, v in log_joint.items():
    print(f"  P({c} | query) = {exp(v - norm):.6f}")

print("\nStep 4: multinomial naive Bayes on five messages, Laplace smoothing alpha = 1")
train = [
    ("spam", "win money now"),
    ("spam", "free money free prize"),
    ("ham", "lunch tomorrow now"),
    ("ham", "meeting tomorrow"),
    ("ham", "free lunch meeting"),
]
vocab = sorted({w for _, text in train for w in text.split()})
print(f"  vocabulary ({len(vocab)} words): {' '.join(vocab)}")
counts: dict[str, dict[str, int]] = {
    c: dict.fromkeys(vocab, 0) for c in ("spam", "ham")
}
docs = {"spam": 0, "ham": 0}
for c, text in train:
    docs[c] += 1
    for w in text.split():
        counts[c][w] += 1
for c in ("spam", "ham"):
    total = sum(counts[c].values())
    shown = ", ".join(f"{w} {n}" for w, n in counts[c].items() if n)
    print(f"  {c}: {docs[c]} messages, {total} words: {shown}")


def score(message: str, alpha: int) -> dict[str, Fraction]:
    out = {}
    for c in ("spam", "ham"):
        total = sum(counts[c].values())
        p = Fraction(docs[c], len(train))
        for w in message.split():
            p *= Fraction(counts[c][w] + alpha, total + alpha * len(vocab))
        out[c] = p
    return out


for message in ("free money now", "free lunch now"):
    for alpha in (1, 0):
        s = score(message, alpha)
        z = sum(s.values())
        post = {c: v / z for c, v in s.items()} if z else {}
        shown = "; ".join(f"{c} {v} = {float(v):.3e}" for c, v in s.items())
        verdict = ", ".join(f"P({c}) = {float(v):.4f}" for c, v in post.items())
        print(f"  '{message}', alpha {alpha}: {shown}; {verdict}")

print("\nStep 5: why software works in logs")
p_word = 0.3
print(f"  0.3 ** 1000 in float64 = {p_word**1000}")
print(f"  1000 * log(0.3)        = {1000 * log(p_word):.4f}")
print(f"  distance to A2 by hand = sqrt(0.5**2 + 2**2) = {sqrt(0.5**2 + 2.0**2):.3f}")
