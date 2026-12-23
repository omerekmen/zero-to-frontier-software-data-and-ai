# 1.12 Numerical computing

[Contents](../README.md) · [Part I](README.md) · [← 1.11 High-dimensional geometry](11-high-dimensional-geometry.md) · [Code](code/)

Every number in a neural network is stored in a few bytes, and almost every arithmetic operation rounds its result. Usually the rounding is invisible. Sometimes it is not: a loss turns into NaN, a variance comes out negative, a model trained in 16-bit precision stops learning, or the same program gives different answers on two runs. This chapter explains how computers represent real numbers, when and why their arithmetic goes wrong, how to tell a hard problem from a bad algorithm, and how modern training and inference push precision as low as 8 or 4 bits without losing accuracy.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | What floating-point numbers are, when arithmetic goes wrong | Explain why 0.1 + 0.2 ≠ 0.3, choose between float64, float32, float16 and bfloat16, recognize cancellation and overflow, and use stable formulas such as log-sum-exp |
| L3 | + Conditioning and stability, Python | Tell an ill-conditioned problem from an unstable algorithm, solve linear systems and least squares the stable way, and sum and average large arrays accurately |
| L4 | + Theory, Rust | Bound rounding errors with the standard model, explain backward stability and the perturbation bound κ(A)·u, and implement compensated summation and bfloat16 rounding |
| L5 | + Architecture | Configure mixed-precision and FP8 training, quantize models for inference, keep softmax and normalization numerically safe, and reason about non-determinism |

**Prerequisites.** Matrices and linear systems from chapter [1.2](02-vectors-and-matrices.md), the singular value decomposition and condition number from chapter [1.3](03-linear-algebra-in-depth.md), and the finite-difference errors of chapter [1.4](04-calculus.md), which are a first example of rounding at work. The L5 layer assumes the training loop of chapter [1.9](09-optimization.md).

## [L2] What floating-point numbers are

### Scientific notation in base 2

A floating-point number is stored as a sign, a significand with a fixed number of binary digits, and an exponent: ± 1.f × 2ᵉ, much like 6.022 × 10²³ in decimal. The number of significand bits sets the *precision* and the exponent bits set the *range*. Most decimal fractions have no finite binary expansion, so they are rounded on input. The value stored for 0.1 is 0.10000000000000000555, and in double precision 0.1 + 0.2 = 0.30000000000000004, not 0.3. Never compare computed floating-point values for exact equality; compare them within a tolerance.

### The formats machine learning uses

| Format | Bits (sign, exponent, significand) | Largest finite | Smallest normal | Typical use |
| --- | --- | --- | --- | --- |
| float64 | 64 (1, 11, 52) | 1.8 × 10³⁰⁸ | 2.2 × 10⁻³⁰⁸ | scientific computing, reference results |
| float32 | 32 (1, 8, 23) | 3.4 × 10³⁸ | 1.2 × 10⁻³⁸ | default for training state and accumulation |
| float16 | 16 (1, 5, 10) | 65,504 | 6.1 × 10⁻⁵ | inference, older mixed-precision training |
| bfloat16 | 16 (1, 8, 7) | 3.4 × 10³⁸ | 1.2 × 10⁻³⁸ | mixed-precision training on modern accelerators |

![float64 carries about 16 significant decimal digits, bfloat16 about 2. ch1_12_numerics.py output, section 1](images/12-1-float64-carries-about-16-significant-decimal.png)

*ch1\_12\_numerics.py output, section 1*

*Machine epsilon* ε is the gap between 1 and the next representable number, and half of it, the *unit roundoff* u, bounds the relative error of rounding any number in range. bfloat16 keeps float32's 8 exponent bits, and therefore its range, but only 7 significand bits: about 2 to 3 significant decimal digits. float16 has 3 more significand bits but only 5 exponent bits, so its largest value is 65,504 and anything below about 6 × 10⁻⁸ becomes zero. Below the smallest normal number, *subnormal* numbers fill the gap to zero with fewer digits, a feature called gradual underflow. Three special values complete the system: +∞, −∞ and NaN ("not a number", the result of 0/0 or ∞ − ∞), which is unequal even to itself.

### The spacing grows with magnitude

The *relative* spacing of floating-point numbers is roughly constant, so the absolute spacing grows with size. In float32 the gap is 1.2 × 10⁻⁷ near 1, 0.001 near 10,000 and 8 near 100 million. Hence, in float32, 10⁸ + 1 − 10⁸ = 0, and 16,777,216 + 1 = 16,777,216: above 2²⁴ not every integer exists. A float32 counter of training steps or tokens silently stops counting there, which is why counters are kept in integer types.

## [L2] When arithmetic goes wrong

Every example in this layer is measured in the Python layer.

### Cancellation

Subtracting two nearly equal numbers cancels their leading digits, and what is left is mostly rounding error. Three classic cases, all in double precision:

| Computation | Naive result | Rewritten | Result |
| --- | --- | --- | --- |
| (1 − cos x)/x² at x = 10⁻⁸ (limit 0.5) | 0 | 2 sin²(x/2)/x² | 0.5 |
| small root of t² − 10⁸ t + 1 (true 10⁻⁸) | 7.45 × 10⁻⁹ | 2c/(b + √(b² − 4c)) | 1.0000000000 × 10⁻⁸ |
| log(1 + 10⁻¹²) | 1.0000889 × 10⁻¹² | log1p(10⁻¹²) | 1.0000000 × 10⁻¹² |

In the first case cos(10⁻⁸) rounds to exactly 1, so the naive formula returns 0. In the second, the textbook quadratic formula subtracts two numbers near 10⁸ and loses a quarter of the answer. In the third, 1 + 10⁻¹² is already rounded before the logarithm sees it. The cure is always to rearrange the formula so that the subtraction happens on exact quantities or disappears; libraries provide log1p, expm1 and similar functions for the common cases.

### Overflow and underflow

exp(1000) is far above the largest float64, so a softmax written as exp(z)/Σ exp(z) returns NaN for logits (1000, 1001, 1002). Subtracting the largest logit first changes nothing mathematically, because the factor e^(−max) cancels, but keeps every exponent at most 0. The probabilities come out as (0.09, 0.2447, 0.6652), and log Σ exp z = 1002.4076 by the *log-sum-exp* trick:

```math
\log \sum_i e^{z_i} = m + \log \sum_i e^{z_i - m}, \qquad m = \max_i z_i .
```

The opposite failure is underflow. The probability of a 1,000-token text whose tokens each have probability 0.01 is 10⁻²⁰⁰⁰, which is zero even in float64, while its log-probability, −4,605 nats, is an ordinary number. Probabilistic code therefore works with log-probabilities and sums them, and deep learning libraries fuse operations, such as log-softmax with the negative log-likelihood or the sigmoid with binary cross-entropy, so that the large and small intermediate values never appear.

### Rules of thumb

- Do not subtract nearly equal quantities when the formula can be rearranged.
- Work with logarithms of probabilities, and use the fused, logit-based loss functions.
- Keep intermediate values near 1 in magnitude; normalization layers and careful initialization do this inside networks.
- Never test computed floating-point values for exact equality.

## [L3] Conditioning and stability

### Two different questions

When a computed answer is inaccurate, there are two possible culprits. The *problem* may be ill-conditioned: its exact answer changes a lot when its inputs change a little, so rounding the inputs alone already spoils it. Or the *algorithm* may be unstable: it adds error that the problem itself did not demand. The *condition number* measures the first, as the worst ratio of relative output change to relative input change. For solving Ax = b it is κ(A) = σmax/σmin, the ratio of the extreme singular values from chapter [1.3](03-linear-algebra-in-depth.md). An algorithm is *backward stable* if its answer is the exact answer to a slightly perturbed problem, perturbed by a few units of roundoff. The two combine into the most useful rule of numerical computing:

```math
\text{relative forward error} \;\lesssim\; \kappa \times \text{relative backward error} \;\approx\; \kappa\, u .
```

### Linear systems

Hilbert matrices, Hᵢⱼ = 1/(i + j − 1), are the standard ill-conditioned example. In the Python layer, solving Hx = b with LU factorization and partial pivoting (`np.linalg.solve`) leaves a residual of about 10⁻¹⁶ at every size: the algorithm is backward stable. The error, though, grows with the condition number, as the rule predicts.

| n | κ(H) | Error with solve | Error with inv(H) @ b |
| --- | --- | --- | --- |
| 4 | 1.55 × 10⁴ | 3.4 × 10⁻¹⁴ | 1.0 × 10⁻¹² |
| 8 | 1.53 × 10¹⁰ | 6.7 × 10⁻⁸ | 4.9 × 10⁻⁷ |
| 12 | 1.62 × 10¹⁶ | 0.13 | 2.7 |

At n = 12 the condition number is about 1/u, and no double-precision method can deliver any correct digits. Computing the inverse and multiplying is consistently worse than solving, and slower: never form an inverse to solve a system. Use a factorization (LU in general, Cholesky for symmetric positive definite matrices, QR for least squares), or an iterative method for large sparse systems.

### Least squares

The normal equations AᵀAx = Aᵀy solve least squares in one line, but forming AᵀA squares the condition number. For a degree-8 polynomial fit on \[0, 1\], κ(A) = 6.8 × 10⁵ becomes κ(AᵀA) = 4.6 × 10¹¹, and the fitted coefficients are wrong in the sixth digit (error 1.4 × 10⁻⁶). QR factorization and the SVD-based `lstsq` work with A directly and get errors near 10⁻¹². Ridge regularization, adding λI to AᵀA, is also a conditioning fix: it bounds the smallest eigenvalue away from zero.

### Summation and averages

Adding n numbers one after another can accumulate an error proportional to n. Summing a million uniform float32 values sequentially gives a relative error of 5.0 × 10⁻⁶, about 80 units of roundoff. *Pairwise* summation, which adds in a balanced tree and is what NumPy does, gets 1.8 × 10⁻⁸, and *Kahan's compensated summation*, which carries each addition's rounding error into the next, gets the same. Both are then limited only by rounding the final answer once. Floating-point addition is not associative, so the order matters: the same million values summed pairwise in five random orders gave two different results. This is the root of the run-to-run differences of parallel code, which the L5 layer returns to.

The textbook formula Var(X) = E\[X²\] − E\[X\]² is a cancellation trap. For data with mean 10⁹ and variance 1 it returns 128, because both terms are near 10¹⁸, where consecutive float64 numbers are 128 apart. The two-pass formula, which subtracts the mean first, and Welford's one-pass update from chapter [1.7](07-probability.md) both return 0.9971, the sample variance.

## [L3] Python: every failure and fix, measured

The script prints the properties of each format, reproduces the cancellation, overflow, summation, variance and conditioning failures of the L2 and L3 layers next to their fixes, and simulates low-precision accumulation and gradient underflow for the L5 layer. NumPy has no bfloat16 type, so the script rounds float32 values to bfloat16 by bit manipulation, the same rounding the Rust layer implements. It runs in about two seconds.

```python
"""Chapter 1.12 Numerical computing: floating point, cancellation, summation, variance, stable softmax,
conditioning of linear systems and least squares, and low-precision formats.

Run:  python3 ch1_12_numerics.py      (about 2 seconds)
Tested with Python 3.15.2 and NumPy 2.5.5.
"""
import math

import numpy as np

rng = np.random.default_rng(12)


def to_bf16(x):
    """Round float32 values to bfloat16 (round to nearest, ties to even) and return them as float32."""
    b = np.asarray(x, dtype=np.float32).view(np.uint32).astype(np.uint64)
    b = (b + 0x7FFF + ((b >> 16) & 1)) & 0xFFFF0000
    return b.astype(np.uint32).view(np.float32)


# --- 1. What floating-point numbers are ------------------------------------------------------
print(f"1. 0.1 + 0.2 == 0.3 is {0.1 + 0.2 == 0.3}; 0.1 + 0.2 = {0.1 + 0.2!r}; 0.1 is stored as {0.1:.20f}")
print("   format      bits   machine epsilon   largest finite   smallest normal   smallest subnormal")
for name, t in [("float64", np.float64), ("float32", np.float32), ("float16", np.float16)]:
    fi = np.finfo(t)
    print(f"   {name:<9}   {fi.bits:4d}   {fi.eps:15.3e}   {fi.max:14.3e}   {fi.tiny:15.3e}   {fi.smallest_subnormal:18.3e}")
bf_max = float(np.frombuffer(np.array([0x7F7F0000], dtype=np.uint32).tobytes(), dtype=np.float32)[0])
print(f"   {'bfloat16':<9}   {16:4d}   {2.0**-7:15.3e}   {bf_max:14.3e}   {2.0**-126:15.3e}   {2.0**-133:18.3e}")
print(f"   spacing of float32 numbers near 1, 1e4, 1e8: "
      f"{np.spacing(np.float32(1)):.2e}, {np.spacing(np.float32(1e4)):.2e}, {np.spacing(np.float32(1e8)):.2e}")
print(f"   float32: 1e8 + 1 - 1e8 = {np.float32(1e8) + np.float32(1) - np.float32(1e8)}; "
      f"16,777,216 + 1 = {np.float32(16_777_216) + np.float32(1):,.0f}")

# --- 2. Cancellation ---------------------------------------------------------------------------
x = 1e-8
print("\n2. Catastrophic cancellation and how to avoid it (float64)")
print(f"   (1 - cos x) / x^2 at x = 1e-8: naive {(1 - math.cos(x)) / x**2:.6f}, "
      f"rewritten as 2 sin^2(x/2) / x^2: {2 * math.sin(x / 2) ** 2 / x**2:.6f} (exact limit 0.5)")
b, c = 1e8, 1.0                                       # roots of t^2 - b t + c = 0
naive_small = (b - math.sqrt(b * b - 4 * c)) / 2
stable_small = 2 * c / (b + math.sqrt(b * b - 4 * c))
print(f"   small root of t^2 - 1e8 t + 1: naive {naive_small:.10e}, stable {stable_small:.10e} (true 1.0000000000e-08)")
print(f"   log(1 + 1e-12): naive {math.log(1 + 1e-12):.10e}, log1p {math.log1p(1e-12):.10e}")
print(f"   exp(1e-12) - 1: naive {math.exp(1e-12) - 1:.10e}, expm1 {math.expm1(1e-12):.10e}")

# --- 3. Summation: naive, pairwise, compensated --------------------------------------------------
n = 1_000_000
vals = rng.random(n, dtype=np.float32)
exact = math.fsum(vals.astype(np.float64))            # exactly rounded sum of the float32 values
naive = np.float32(0)
for v in vals:                                        # one float32 addition after another
    naive = np.float32(naive + v)
kahan, comp = np.float32(0), np.float32(0)
for v in vals:                                        # Kahan: carry the rounding error forward
    y = np.float32(v - comp)
    t = np.float32(kahan + y)
    comp = np.float32((t - kahan) - y)
    kahan = t
pairwise = vals.sum()                                 # NumPy sums float32 arrays pairwise
print(f"\n3. Sum of {n:,} uniform float32 values in [0, 1): relative error against the exact sum")
print(f"   sequential float32   {abs(naive - exact) / exact:.2e}")
print(f"   pairwise (np.sum)    {abs(float(pairwise) - exact) / exact:.2e}")
print(f"   Kahan float32        {abs(float(kahan) - exact) / exact:.2e}")
print(f"   (float32 unit roundoff {np.finfo(np.float32).eps / 2:.2e})")
shuffled = [float(rng.permutation(vals).sum()) for _ in range(5)]
print(f"   the same values summed pairwise in 5 random orders give {len(set(shuffled))} different results")

# --- 4. Variance: the textbook formula fails, Welford does not ----------------------------------
data = 1e9 + rng.normal(size=100_000)                 # true variance 1, huge mean
naive_var = np.mean(data**2) - np.mean(data) ** 2
two_pass = np.mean((data - data.mean()) ** 2)
mean, m2 = 0.0, 0.0
for k, xk in enumerate(data, start=1):                # Welford's one-pass update (chapter 1.7)
    delta = xk - mean
    mean += delta / k
    m2 += delta * (xk - mean)
print("\n4. Variance of 1e9 + N(0, 1) noise, 100,000 points, float64")
print(f"   E[x^2] - E[x]^2  {naive_var:12.4f}\n   two-pass         {two_pass:12.4f}\n   Welford          {m2 / len(data):12.4f}")

# --- 5. Overflow in softmax and log-sum-exp -------------------------------------------------------
z = np.array([1000.0, 1001.0, 1002.0])
with np.errstate(over="ignore", invalid="ignore"):
    naive_sm = np.exp(z) / np.exp(z).sum()
m = z.max()
stable_sm = np.exp(z - m) / np.exp(z - m).sum()
print("\n5. Softmax of logits (1000, 1001, 1002)")
print(f"   naive exp(z) / sum exp(z):  {naive_sm}")
print(f"   shifted by max(z):          {np.round(stable_sm, 4)}; log-sum-exp = {m + math.log(np.exp(z - m).sum()):.4f}")
with np.errstate(over="ignore"):
    naive_sig = 1 / (1 + np.exp(np.float32(1000)))
print(f"   float32 sigmoid(-1000): naive 1/(1+exp(1000)) = {naive_sig}, log-sigmoid via -log1p(exp(-|z|)) - max(-z, 0) "
      f"= {-math.log1p(math.exp(-1000)) - 1000:.1f}")

# --- 6. Conditioning: Hilbert systems are solved backward-stably but not accurately --------------
print("\n6. Solving H x = b for the Hilbert matrix H_ij = 1/(i + j - 1), true x all ones (float64)")
print("   n     condition number   relative error, solve   relative error, inv(H) @ b   relative residual, solve")
for size in [4, 8, 12]:
    i = np.arange(1, size + 1)
    H = 1 / (i[:, None] + i[None, :] - 1)
    x_true = np.ones(size)
    rhs = H @ x_true
    x_solve = np.linalg.solve(H, rhs)
    x_inv = np.linalg.inv(H) @ rhs
    err = lambda v: np.linalg.norm(v - x_true) / np.linalg.norm(x_true)   # noqa: E731
    res = np.linalg.norm(H @ x_solve - rhs) / np.linalg.norm(rhs)
    print(f"   {size:2d}   {np.linalg.cond(H):16.2e}   {err(x_solve):21.2e}   {err(x_inv):26.2e}   {res:24.2e}")

# --- 7. Least squares: normal equations square the condition number ------------------------------
t = np.linspace(0, 1, 200)
A = np.vander(t, 9, increasing=True)                  # polynomial of degree 8
coef_true = rng.normal(size=9)
y = A @ coef_true
normal = np.linalg.solve(A.T @ A, A.T @ y)
Q, R = np.linalg.qr(A)
qr = np.linalg.solve(R, Q.T @ y)
lst = np.linalg.lstsq(A, y, rcond=None)[0]
rel = lambda v: np.linalg.norm(v - coef_true) / np.linalg.norm(coef_true)   # noqa: E731
print(f"\n7. Degree-8 polynomial fit on [0, 1], exact data: cond(A) = {np.linalg.cond(A):.2e}, "
      f"cond(A^T A) = {np.linalg.cond(A.T @ A):.2e}")
print(f"   coefficient error: normal equations {rel(normal):.2e}, QR {rel(qr):.2e}, lstsq (SVD) {rel(lst):.2e}")

# --- 8. Low precision: accumulating a dot product --------------------------------------------------
a = rng.normal(size=4096).astype(np.float32)
bvec = rng.normal(size=4096).astype(np.float32)
ref = math.fsum((a.astype(np.float64) * bvec.astype(np.float64)).tolist())
prods = a * bvec
acc16, accb, acc32 = np.float16(0), np.float32(0), np.float32(0)
for p in prods:
    acc16 = np.float16(acc16 + np.float16(p))         # float16 inputs, float16 accumulator
    accb = to_bf16(np.float32(accb) + to_bf16(p))[()]  # bfloat16 inputs, bfloat16 accumulator
    acc32 = np.float32(acc32 + p)
mixed = float(np.sum(to_bf16(a).astype(np.float64) * to_bf16(bvec).astype(np.float64)))
print("\n8. Dot product of two length-4096 Gaussian vectors, sequential accumulation: relative error")
print(f"   float16 accumulate  {abs(float(acc16) - ref) / abs(ref):.2e}")
print(f"   bfloat16 accumulate {abs(float(accb) - ref) / abs(ref):.2e}")
print(f"   float32 accumulate  {abs(float(acc32) - ref) / abs(ref):.2e}")
print(f"   bfloat16 inputs, wide accumulator (as tensor cores do) {abs(mixed - ref) / abs(ref):.2e}")

# --- 9. Small gradients: underflow in float16, loss scaling, bfloat16 ---------------------------
grads = np.exp(rng.uniform(np.log(1e-10), np.log(1e-2), size=100_000)).astype(np.float32)
lost16 = np.mean(grads.astype(np.float16) == 0)
lost16_scaled = np.mean((grads * 1024).astype(np.float16) == 0)
lostbf = np.mean(to_bf16(grads) == 0)
print("\n9. 100,000 gradient magnitudes spread log-uniformly over [1e-10, 1e-2]: share that becomes 0")
print(f"   cast to float16: {lost16:.3f}   scaled by 1024 first: {lost16_scaled:.3f}   cast to bfloat16: {lostbf:.3f}")
```

Output:

```text
1. 0.1 + 0.2 == 0.3 is False; 0.1 + 0.2 = 0.30000000000000004; 0.1 is stored as 0.10000000000000000555
   format      bits   machine epsilon   largest finite   smallest normal   smallest subnormal
   float64       64         2.220e-16       1.798e+308        2.225e-308           4.941e-324
   float32       32         1.192e-07        3.403e+38         1.175e-38            1.401e-45
   float16       16         9.766e-04        6.550e+04         6.104e-05            5.960e-08
   bfloat16      16         7.812e-03        3.390e+38         1.175e-38            9.184e-41
   spacing of float32 numbers near 1, 1e4, 1e8: 1.19e-07, 9.77e-04, 8.00e+00
   float32: 1e8 + 1 - 1e8 = 0.0; 16,777,216 + 1 = 16,777,216

2. Catastrophic cancellation and how to avoid it (float64)
   (1 - cos x) / x^2 at x = 1e-8: naive 0.000000, rewritten as 2 sin^2(x/2) / x^2: 0.500000 (exact limit 0.5)
   small root of t^2 - 1e8 t + 1: naive 7.4505805969e-09, stable 1.0000000000e-08 (true 1.0000000000e-08)
   log(1 + 1e-12): naive 1.0000889006e-12, log1p 1.0000000000e-12
   exp(1e-12) - 1: naive 1.0000889006e-12, expm1 1.0000000000e-12

3. Sum of 1,000,000 uniform float32 values in [0, 1): relative error against the exact sum
   sequential float32   5.00e-06
   pairwise (np.sum)    1.78e-08
   Kahan float32        1.78e-08
   (float32 unit roundoff 5.96e-08)
   the same values summed pairwise in 5 random orders give 2 different results

4. Variance of 1e9 + N(0, 1) noise, 100,000 points, float64
   E[x^2] - E[x]^2      128.0000
   two-pass               0.9971
   Welford                0.9971

5. Softmax of logits (1000, 1001, 1002)
   naive exp(z) / sum exp(z):  [nan nan nan]
   shifted by max(z):          [0.09   0.2447 0.6652]; log-sum-exp = 1002.4076
   float32 sigmoid(-1000): naive 1/(1+exp(1000)) = 0.0, log-sigmoid via -log1p(exp(-|z|)) - max(-z, 0) = -1000.0

6. Solving H x = b for the Hilbert matrix H_ij = 1/(i + j - 1), true x all ones (float64)
   n     condition number   relative error, solve   relative error, inv(H) @ b   relative residual, solve
    4           1.55e+04                3.37e-14                     1.03e-12                   0.00e+00
    8           1.53e+10                6.74e-08                     4.85e-07                   1.58e-16
   12           1.62e+16                1.29e-01                     2.73e+00                   1.15e-16

7. Degree-8 polynomial fit on [0, 1], exact data: cond(A) = 6.77e+05, cond(A^T A) = 4.59e+11
   coefficient error: normal equations 1.43e-06, QR 5.34e-12, lstsq (SVD) 1.69e-12

8. Dot product of two length-4096 Gaussian vectors, sequential accumulation: relative error
   float16 accumulate  3.23e-03
   bfloat16 accumulate 9.17e-02
   float32 accumulate  7.33e-07
   bfloat16 inputs, wide accumulator (as tensor cores do) 2.87e-03

9. 100,000 gradient magnitudes spread log-uniformly over [1e-10, 1e-2]: share that becomes 0
   cast to float16: 0.310   scaled by 1024 first: 0.000   cast to bfloat16: 0.000
```

**Reading it.** Section 1's last line shows the two faces of limited precision, absorption and lost integers. Section 3 shows the n-fold growth of sequential rounding and its removal: pairwise and Kahan summation land within a third of a unit of roundoff of the exact sum. Section 6 is the cleanest demonstration of the rule forward error ≈ κ · u. The residuals stay at or below 10⁻¹⁶ while the errors grow with κ(H), always below the bound κ(H) · u, which is about 2 × 10⁻¹², 2 × 10⁻⁶ and 2 for the three sizes. In section 8, accumulating 4,096 products in bfloat16 loses 9% of the result, because once the running sum is large each new product is rounded to 2 or 3 digits relative to it. Rounding only the inputs to bfloat16 and accumulating in a wide register, which is what matrix hardware does, costs 0.3%. Section 9 explains loss scaling: 31% of these gradient values vanish when cast to float16, none after multiplying by 1,024 first, and none in bfloat16, whose range matches float32.

## [L4] Theory: rounding error analysis

### The standard model

IEEE 754 requires the basic operations to be *correctly rounded*: the computed result is the exact result rounded to the nearest representable number. That gives one model from which all the analysis follows. For ∘ any of +, −, ×, ÷ and for the square root, with no overflow or underflow,

```math
\mathrm{fl}(x \circ y) = (x \circ y)(1 + \delta), \qquad \lvert\delta\rvert \le u,
```

where the unit roundoff u is 2⁻⁵³ ≈ 1.1 × 10⁻¹⁶ in float64, 2⁻²⁴ ≈ 6.0 × 10⁻⁸ in float32, 2⁻¹¹ in float16 and 2⁻⁸ ≈ 3.9 × 10⁻³ in bfloat16. The Rust layer checks the last one directly: over a million random values, the largest relative error of rounding to bfloat16 was 3.891 × 10⁻³, just under 2⁻⁸ = 3.906 × 10⁻³. Products of such factors are handled with the constant γₙ = nu/(1 − nu): if |δᵢ| ≤ u then ∏(1 + δᵢ)^(±1) = 1 + θₙ with |θₙ| ≤ γₙ.

### Error bounds for summation

Recursive summation, sₖ = fl(sₖ₋₁ + xₖ), commits one rounding per addition, and the early terms pass through all later ones. Unrolling the recursion with the standard model gives

```math
\lvert \hat s_n - s_n \rvert \;\le\; \gamma_{n-1} \sum_{i=1}^{n} \lvert x_i \rvert \;\approx\; n\,u \sum_i \lvert x_i \rvert .
```

Pairwise summation passes each term through only ⌈log₂ n⌉ additions, so the bound becomes γ with subscript ⌈log₂ n⌉. Kahan's compensated summation achieves (2u + O(nu²)) Σ |xᵢ|, independent of n to first order (Higham, 2002). The worst-case bounds are pessimistic, because rounding errors of random sign partly cancel. For a million float32 values the recursive bound is nu ≈ 0.06, while the Python layer measured 5.0 × 10⁻⁶. They do predict the ranking, though, and they hold for adversarial inputs.

Compensated methods have their own failure modes. Kahan's correction assumes the running sum is larger than the incoming term, so the sum 1 + 10⁸ + 1 − 10⁸ comes out as 0 in float32, while Neumaier's variant, which compares the two before choosing how to compute the correction, gets 2. Neumaier accumulates its corrections separately, though, and the Rust layer shows the consequence: summing a million copies of 0.1 in float32, the correction grows to about −958, and rounding it costs accuracy that Kahan's method, which feeds the correction back at every step, does not lose.

### Backward error and backward stability

The *forward error* of a computed ŷ compares it with the true f(x). The *backward error* asks for the smallest perturbation Δx such that ŷ = f(x + Δx) exactly. An algorithm is backward stable when the backward error is a modest multiple of u for every input. Summation is backward stable: the recursive sum is the exact sum of the xᵢ(1 + θᵢ), with |θᵢ| ≤ γₙ₋₁. Householder QR is backward stable for every matrix. Gaussian elimination with partial pivoting computes the exact solution of (A + ΔA)x̂ = b with ‖ΔA‖ ≤ cₙ u ρ ‖A‖, where the *growth factor* ρ can reach 2ⁿ⁻¹ for specially constructed matrices (Wilkinson's example) but is small for matrices met in practice, which is why `solve` is trusted everywhere.

### Perturbation bounds for linear systems

Suppose (A + ΔA)(x + Δx) = b + Δb with ‖ΔA‖ ≤ ε‖A‖, ‖Δb‖ ≤ ε‖b‖ and κ(A)ε < 1. Then

```math
\frac{\lVert \Delta x \rVert}{\lVert x \rVert} \;\le\; \frac{2\,\kappa(A)\,\varepsilon}{1 - \kappa(A)\,\varepsilon}, \qquad \kappa(A) = \lVert A \rVert\,\lVert A^{-1} \rVert = \frac{\sigma_{\max}}{\sigma_{\min}} \text{ in the 2-norm}.
```

A backward stable solver makes ε a small multiple of u, so the relative forward error is about κ(A)u, the rule of the L3 layer, and the Hilbert systems obey it: the errors stay below κ(H)u at every size. For least squares, the sensitivity of the solution has two parts, one proportional to κ(A) and one to κ(A)² times the relative size of the residual. A QR-based solver pays the κ(A)² term only when the residual is large. The normal equations pay it always, because forming AᵀA squares the condition number before any solving starts. With exact data, as in the Python layer, that is the whole difference between errors of 10⁻¹² and 10⁻⁶.

### Error in low-precision dot products

For a dot product of length n whose inputs are rounded to a format with unit roundoff uᵢ and whose products are accumulated in a format with unit roundoff uₐ, the same analysis gives

```math
\bigl\lvert \widehat{a^\top b} - a^\top b \bigr\rvert \;\lesssim\; \bigl(2u_i + n\,u_a\bigr) \sum_{j=1}^{n} \lvert a_j b_j \rvert .
```

With bfloat16 inputs and a float32 accumulator the input term 2 × 2⁻⁸ dominates, whatever n is; with a bfloat16 accumulator the n uₐ term grows with the length. This is why matrix hardware multiplies low-precision inputs but accumulates in float32, and why section 8 of the Python layer measured 0.3% error for the first arrangement and 9% for the second at n = 4,096.

## [L4] Rust: summation and bfloat16

The crate `numerics` implements the four summation algorithms of the theory layer, a reference sum in f64, rounding between f32 and bfloat16 by bit manipulation, and a stable log-sum-exp and softmax. Its demo draws data from the `prob` crate of chapter [1.7](07-probability.md).

```toml
[package]
name = "numerics"
version = "0.1.0"
edition = "2024"

[dependencies]
prob = { path = "../prob" }
```

`src/lib.rs`, without its tests:

```rust
//! Chapter 1.12: summation algorithms, bfloat16 rounding, and a stable log-sum-exp and softmax.

/// Adds the values one after another in f32.
pub fn naive_sum(xs: &[f32]) -> f32 {
    xs.iter().fold(0.0, |acc, &x| acc + x)
}

/// Pairwise (cascade) summation: split in halves until blocks of at most 128 values,
/// which are summed naively. The error grows like log n instead of n.
pub fn pairwise_sum(xs: &[f32]) -> f32 {
    if xs.len() <= 128 {
        naive_sum(xs)
    } else {
        let (left, right) = xs.split_at(xs.len() / 2);
        pairwise_sum(left) + pairwise_sum(right)
    }
}

/// Kahan's compensated summation: the rounding error of each addition is carried into the next.
pub fn kahan_sum(xs: &[f32]) -> f32 {
    let (mut sum, mut comp) = (0.0f32, 0.0f32);
    for &x in xs {
        let y = x - comp;
        let t = sum + y;
        comp = (t - sum) - y;
        sum = t;
    }
    sum
}

/// Neumaier's variant of Kahan summation, also correct when a term is larger than the running sum.
/// Its correction is accumulated separately, so it must stay small for f32 to hold it exactly.
pub fn neumaier_sum(xs: &[f32]) -> f32 {
    let (mut sum, mut comp) = (0.0f32, 0.0f32);
    for &x in xs {
        let t = sum + x;
        if sum.abs() >= x.abs() {
            comp += (sum - t) + x;
        } else {
            comp += (x - t) + sum;
        }
        sum = t;
    }
    sum + comp
}

/// Reference sum of f32 values computed in f64 with Neumaier compensation.
pub fn reference_sum(xs: &[f32]) -> f64 {
    let (mut sum, mut comp) = (0.0f64, 0.0f64);
    for &x in xs {
        let x = x as f64;
        let t = sum + x;
        comp += if sum.abs() >= x.abs() {
            (sum - t) + x
        } else {
            (x - t) + sum
        };
        sum = t;
    }
    sum + comp
}

/// Rounds an f32 to bfloat16 (the top 16 bits), to nearest with ties to even. NaN stays NaN.
pub fn f32_to_bf16(x: f32) -> u16 {
    let bits = x.to_bits();
    if x.is_nan() {
        return ((bits >> 16) as u16) | 0x0040; // keep the sign, force a quiet NaN
    }
    let rounding = 0x7FFF + ((bits >> 16) & 1);
    (bits.wrapping_add(rounding) >> 16) as u16
}

pub fn bf16_to_f32(b: u16) -> f32 {
    f32::from_bits((b as u32) << 16)
}

/// log(sum exp(z)) without overflow, by shifting by the maximum.
pub fn log_sum_exp(z: &[f64]) -> f64 {
    let m = z.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    if m == f64::NEG_INFINITY {
        return m;
    }
    m + z.iter().map(|&v| (v - m).exp()).sum::<f64>().ln()
}

/// Softmax computed as exp(z - max) / sum, which keeps every exponent at most 0.
pub fn softmax(z: &[f64]) -> Vec<f64> {
    let m = z.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
    let e: Vec<f64> = z.iter().map(|&v| (v - m).exp()).collect();
    let total: f64 = e.iter().sum();
    e.iter().map(|v| v / total).collect()
}
```

The four tests in the same file check that:

- bfloat16 rounding gives 0x3F80 for 1.0 and 3.140625 for π, rounds exact ties to the even neighbour in both directions, rounds values just above a tie upward, keeps infinity and NaN, and overflows f32::MAX to infinity;
- on a million copies of 0.1, naive summation is off by more than 10⁻³, pairwise by less than 10⁻⁶ and Kahan by less than 10⁻⁷, while Neumaier lands between 10⁻⁶ and 10⁻⁴ because its separately accumulated correction grows large and rounds;
- on 1 + 10⁸ + 1 − 10⁸, Neumaier returns the exact 2 where Kahan and naive summation return 0;
- log-sum-exp of (1000, 1001, 1002) is 1002.4076059644, the softmax sums to 1 within 10⁻¹⁵, and log-sum-exp of all −∞ is −∞.

Writing the softmax test caught a subtle bug in a first version that computed exp(z − log-sum-exp): with logits near 1,000 the rounding of the log-sum-exp itself, about 10⁻¹³, leaked into every probability, and the sum missed 1 by more than 10⁻¹⁵. Normalizing by the computed sum, as the final version does, fixes it. `cargo test --release` passes all four, and `cargo clippy --all-targets` reports nothing.

`src/main.rs` sums ten million values with each method and checks bfloat16 rounding on a million values:

```rust
use std::time::Instant;

use numerics::{
    bf16_to_f32, f32_to_bf16, kahan_sum, naive_sum, neumaier_sum, pairwise_sum, reference_sum,
};
use prob::Rng;

/// A summation method.
type SumFn = fn(&[f32]) -> f32;

fn main() {
    let n = 10_000_000;
    let mut rng = Rng::seed(12);
    let xs: Vec<f32> = (0..n).map(|_| rng.uniform() as f32).collect();
    let exact = reference_sum(&xs);
    println!("1. Sum of {n} uniform f32 values in [0, 1) (reference computed in f64)");
    println!("   method        relative error   time       throughput");
    let methods: [(&str, SumFn); 4] = [
        ("naive", naive_sum),
        ("pairwise", pairwise_sum),
        ("Kahan", kahan_sum),
        ("Neumaier", neumaier_sum),
    ];
    for (name, f) in methods {
        let t0 = Instant::now();
        let s = f(&xs);
        let secs = t0.elapsed().as_secs_f64();
        println!(
            "   {name:<12} {:15.2e}   {:6.1} ms   {:6.0} M values/s",
            (s as f64 - exact).abs() / exact,
            secs * 1e3,
            n as f64 / secs / 1e6
        );
    }

    let m = 1_000_000;
    let (mut max_rel, mut mean_rel) = (0.0f64, 0.0f64);
    for _ in 0..m {
        let x = rng.normal() as f32;
        let r = ((bf16_to_f32(f32_to_bf16(x)) - x) / x).abs() as f64;
        max_rel = max_rel.max(r);
        mean_rel += r / m as f64;
    }
    println!("\n2. Rounding {m} standard normal f32 values to bfloat16");
    println!(
        "   largest relative error {max_rel:.3e} (bound 2^-8 = {:.3e}), mean {mean_rel:.3e}",
        2f64.powi(-8)
    );
}
```

Output of `cargo run --release`:

```text
1. Sum of 10000000 uniform f32 values in [0, 1) (reference computed in f64)
   method        relative error   time       throughput
   naive                2.44e-5      9.9 ms     1014 M values/s
   pairwise             5.63e-8      7.5 ms     1341 M values/s
   Kahan                4.37e-8     22.7 ms      441 M values/s
   Neumaier             4.37e-8     14.2 ms      702 M values/s

2. Rounding 1000000 standard normal f32 values to bfloat16
   largest relative error 3.891e-3 (bound 2^-8 = 3.906e-3), mean 1.410e-3
```

The errors are identical in every run. Over four runs the sums took 9.9 to 11.3 ms (naive), 7.5 to 8.4 ms (pairwise), 22.7 to 26.1 ms (Kahan) and 14.2 to 15.9 ms (Neumaier).

**Reading it.** Pairwise summation is both the most accurate of the cheap methods and the fastest. Its independent partial sums let the compiler vectorize and pipeline the additions, while the naive loop is one long chain of dependent additions. Kahan's four dependent operations per element make it about 2.3 times slower than naive and about 3 times slower than pairwise, for an accuracy gain that pairwise already captures on this data. Compensated summation earns its cost on long sums of values of mixed sign and size, where pairwise's log n growth still matters. The bfloat16 check shows rounding behaving as the standard model says, with errors up to u = 2⁻⁸ and averaging 1.4 × 10⁻³.

## [L5] Architecture: precision in production

### Mixed-precision training

Arithmetic in 16 bits runs several times faster than in 32 on modern accelerators and halves memory traffic, so training keeps most arithmetic in 16 bits and protects the parts that cannot tolerate it. The recipe of Micikevicius et al. (2018):

- Keep a float32 *master copy* of the weights and apply updates to it. An update of relative size 10⁻⁴ is smaller than float16's or bfloat16's spacing near the weight and would be rounded away.
- Run matrix multiplications with 16-bit inputs but accumulate in float32, the arrangement that cost 0.3% instead of 9% in section 8 of the Python layer.
- Keep reductions, softmax, normalization statistics and the loss in float32.
- With float16, scale the loss by a large factor before backpropagation and unscale the gradients before the update, lowering the factor and skipping the step whenever an overflow appears. In section 9, 31% of small gradient values vanished in float16 and none after scaling.

bfloat16, with float32's exponent range, removes the need for loss scaling, which is why it became the default for training on TPUs and recent GPUs (Kalamkar et al., 2019). Its 7-bit significand is coarse, which is acceptable for activations and gradients but not for accumulators or master weights.

### FP8 training

Two 8-bit formats were proposed for training (Micikevicius et al., 2022): E4M3, with 4 exponent and 3 significand bits and a largest value of 448, for weights and activations, and E5M2, with more range and less precision, for gradients. With so few bits, every tensor needs a *scale factor* that maps its values into the representable range, chosen from its recent maximum absolute value. Finer scaling granularity tracks outliers better. DeepSeek-V3, for example, was trained largely in FP8 with scale factors for small tiles and blocks of each tensor rather than one per tensor (DeepSeek-AI, 2024), and accumulations still run at higher precision.

### Quantized inference

Inference tolerates lower precision than training, because no small updates have to survive. Weights and sometimes activations are stored as 8-bit or 4-bit integers q with a scale s and an optional zero point z, x ≈ s(q − z), per tensor, per output channel or per group of 32 to 128 weights. Two difficulties dominate. *Outliers*: a few activation features in large language models are orders of magnitude larger than the rest, and a shared scale fitted to them crushes everything else into a handful of levels; LLM.int8() keeps those features in 16 bits (Dettmers et al., 2022). *Error accumulation*: rounding every weight independently compounds through the layers, so post-training methods such as GPTQ round weights one at a time and adjust the remaining ones to compensate, using second-order information (Frantar et al., 2023). 4-bit weights with 16-bit activations are now a common deployment point for large models; QLoRA fine-tunes adapters on top of a frozen 4-bit base model (Dettmers et al., 2023).

### Numerically safe building blocks

- *Softmax and attention.* Shifting by the maximum is not optional. FlashAttention (Dao et al., 2022) computes attention block by block without storing the full matrix of scores, using the *online softmax* of Milakov and Gimelshein (2018): it keeps a running maximum and a running sum, rescaling the partial results whenever the maximum grows.
- *Losses.* Use fused log-softmax with negative log-likelihood, or binary cross-entropy on logits, never the logarithm of a computed probability.
- *Epsilons.* Normalization layers and Adam add a small ε to denominators. In float16, 10⁻⁸, Adam's usual default, rounds to 0, so optimizer states and their arithmetic stay in float32, or ε is raised.
- *Counters and indices.* Above 2²⁴ float32 cannot represent every integer, so step counts, token counts and positions belong in integer types.

### Non-determinism

Because floating-point addition is not associative, any change in the order of a reduction can change the result in the last bits, and in a long computation those bits can grow into different predictions. Parallel reductions that use atomic additions produce run-to-run differences, so frameworks offer deterministic modes (in PyTorch, `torch.use_deterministic_algorithms`) at some cost in speed. In large-language-model serving, He and Thinking Machines Lab (2025) traced most of the variation users see to a different cause: kernels whose reduction order depends on the batch size, combined with batches whose size depends on server load. Their fix is *batch-invariant* kernels. For research, the practical rules are to fix seeds, enable deterministic algorithms when comparing small effects, and report variation across runs rather than single numbers.

## Summary

- Floating-point numbers are binary scientific notation with fixed precision. Most decimal fractions are rounded on input, the absolute spacing grows with magnitude, and exact equality tests on computed values are a bug.
- float64 carries about 16 significant decimal digits, float32 about 7, float16 about 3 with a narrow range, and bfloat16 about 2 with float32's range.
- Cancellation, overflow and underflow cause most practical failures. Rearranged formulas (log1p, expm1, the stable quadratic formula), the log-sum-exp shift and log-space probabilities fix them.
- Accuracy depends on both the problem's condition number and the algorithm's stability: forward error ≈ κ × u for a backward stable algorithm. Solve systems with factorizations, never inverses, and least squares with QR or the SVD, not the normal equations.
- Sequential summation errors grow with n. Pairwise summation (fast and accurate) and compensated summation remove most of it, and the textbook variance formula should be replaced by two-pass or Welford updates.
- The standard model fl(x ∘ y) = (x ∘ y)(1 + δ), |δ| ≤ u, yields error bounds for summation, dot products and linear systems, and explains why low-precision inputs need wide accumulators.
- Production training mixes 16-bit and 8-bit arithmetic with float32 master weights, accumulators and scale factors; inference quantizes to 8 or 4 bits with care for outliers; and reduction order, including its dependence on batch size, is the main source of non-determinism.

## Cheat sheet

| Topic | Rule or number |
| --- | --- |
| Unit roundoff u | float64 1.1 × 10⁻¹⁶; float32 6.0 × 10⁻⁸; float16 4.9 × 10⁻⁴; bfloat16 3.9 × 10⁻³ |
| Range | float16 max 65,504, smallest normal 6.1 × 10⁻⁵; bfloat16 and float32 max 3.4 × 10³⁸ |
| Integers | exact up to 2⁵³ in float64, 2²⁴ in float32, 2¹¹ in float16, 2⁸ in bfloat16 |
| Standard model | fl(x ∘ y) = (x ∘ y)(1 + δ), \|δ\| ≤ u |
| Cancellation | rearrange: log1p, expm1, 2c/(b + √(b² − 4c)), 2 sin²(x/2) |
| Log-sum-exp | m + log Σ e^(zᵢ − m), m = max zᵢ; softmax = e^(z − m)/Σ |
| Products of probabilities | sum log-probabilities instead |
| Conditioning | forward error ≲ κ × backward error; κ(A) = σmax/σmin |
| Linear systems | LU with pivoting (`solve`), Cholesky if symmetric positive definite; never inv(A) @ b |
| Least squares | QR or SVD; normal equations square κ |
| Summation | recursive error ≤ γₙ₋₁ Σ\|xᵢ\|; pairwise γ with ⌈log₂ n⌉; Kahan 2u + O(nu²) |
| Variance | two-pass or Welford, never E\[x²\] − E\[x\]² |
| Dot products | error ≲ (2uᵢ + n uₐ) Σ\|aⱼbⱼ\|: low-precision inputs, float32 accumulation |
| Mixed precision | float32 master weights; 16-bit matrix inputs, float32 accumulation; loss scaling for float16 only |
| FP8 | E4M3 (max 448) forward, E5M2 backward, per-tensor or per-block scale factors |
| Quantization | x ≈ s(q − z) per channel or group; handle outlier features; GPTQ-style error compensation |
| Non-determinism | non-associative reductions, atomics, batch-size-dependent kernels; deterministic modes and batch-invariant kernels |

## Exercises

1. **L2.** Which decimal fractions can be represented exactly in binary floating point? Use the answer to explain 0.1 + 0.2 ≠ 0.3.
2. **L2.** What is the largest N such that every integer from 0 to N is exactly representable in float16?
3. **L2.** Rewrite √(x + 1) − √x so that it is accurate for large x.
4. **L2.** Compute log(e^(−1000) + e^(−1001)) without underflow.
5. **L3.** A matrix has condition number 10¹⁰. Roughly how many correct significant digits should a backward stable solver deliver in float64? In float32?
6. **L3.** Explain, with the numbers of the Python layer, why the normal equations are worse than QR for least squares.
7. **L3.** Why does E\[x²\] − E\[x\]² return 128 for data with mean 10⁹ and variance 1?
8. **L3.** Why can summing the same array twice on a GPU give results that differ in the last digits?
9. **L4.** Sketch the proof that recursive summation satisfies |ŝₙ − sₙ| ≤ γₙ₋₁ Σ |xᵢ|.
10. **L4.** For which inputs does Kahan summation fail, and how does Neumaier's variant fix it? What new weakness does the variant have?
11. **L4.** Prove that if Ax = b and A(x + Δx) = b + Δb, then ‖Δx‖/‖x‖ ≤ κ(A) ‖Δb‖/‖b‖.
12. **L4.** Extend the Rust crate with f32-to-float16 rounding, including subnormals and overflow, and give three test values.
13. **L5.** Why does mixed-precision training keep a float32 master copy of the weights? Use a weight of 1.0 and an update of 10⁻⁴ in bfloat16.
14. **L5.** What happens to Adam's default ε = 10⁻⁸ in float16?
15. **L5.** A layer's activations include a few features 100 times larger than typical. What does per-tensor int8 quantization do to the typical values?
16. **L5.** Why can an API return different answers to the same prompt at temperature 0?

**Answer sketches.**

1. Exactly those whose reduced denominator is a power of 2 and that fit in the significand, such as 0.5, 0.25 and 0.375. 0.1 = 1/10 has the factor 5 in its denominator and an infinite binary expansion, so 0.1, 0.2 and 0.3 are all rounded, and the rounded 0.1 + 0.2 lands on a different double from the rounded 0.3.
2. 2¹¹ = 2,048. float16 has 11 significant bits counting the hidden bit, so from 2,048 to 4,096 the spacing is 2 and 2,049 is not representable.
3. Multiply and divide by the conjugate: 1/(√(x + 1) + √x), which has no subtraction.
4. With m = −1000: −1000 + log(1 + e^(−1)) = −1000 + 0.3133 = −999.6867.
5. About 16 − 10 = 6 digits in float64. In float32, with about 7 digits, the condition number exceeds 1/u and there may be no correct digits at all.
6. Forming AᵀA squares the condition number, 6.8 × 10⁵ to 4.6 × 10¹¹, and any solver applied to it inherits that: coefficient error 1.4 × 10⁻⁶ against 5.3 × 10⁻¹² for QR, which works with A directly.
7. Both terms are about 10¹⁸, where consecutive float64 numbers are 128 apart, so their difference can only be a multiple of 128; the true difference of about 1 is lost entirely.
8. Floating-point addition is not associative, and parallel reductions may combine partial sums in a different order on each run, for example through atomic additions, or in a different order for different batch sizes.
9. Each partial sum is ŝₖ = (ŝₖ₋₁ + xₖ)(1 + δₖ). Unrolling, x₁ is multiplied by n − 1 factors (1 + δ), x₂ by n − 1, x₃ by n − 2, and so on, and each product of k such factors is 1 + θ with |θ| ≤ γₖ ≤ γₙ₋₁. Subtract the exact sum and apply the triangle inequality.
10. Kahan's correction (t − sum) − y assumes |sum| ≥ |y|; when an incoming term dominates, the small running sum's own error is lost, as in 1 + 10⁸ + 1 − 10⁸, which Kahan sums to 0. Neumaier computes the correction from whichever operand is larger and gets 2. Its corrections accumulate in a separate variable, which can grow large and round, as on a million copies of 0.1 in float32.
11. AΔx = Δb gives ‖Δx‖ ≤ ‖A⁻¹‖‖Δb‖, and b = Ax gives ‖b‖ ≤ ‖A‖‖x‖, so 1/‖x‖ ≤ ‖A‖/‖b‖. Multiply.
12. Handle the exponent range: normal values re-bias the exponent from 127 to 15 and round the 23-bit fraction to 10 bits to nearest even; values below 2⁻¹⁴ shift into subnormals before rounding; values that round above 65,504 become infinity. Tests: 1.0 gives 0x3C00, 65,504 gives 0x7BFF, and 2⁻²⁴ gives 0x0001, the smallest subnormal.
13. Near 1.0 bfloat16 numbers are 2⁻⁷ ≈ 0.0078 apart, so 1.0 + 10⁻⁴ rounds back to 1.0 and the update is lost. Millions of such small updates are how training makes progress, so they are accumulated in float32.
14. It rounds to 0, because it is below half the smallest float16 subnormal (about 3 × 10⁻⁸), and a zero second-moment estimate then divides by zero. Keep optimizer state and arithmetic in float32 or raise ε.
15. A shared scale is set by the largest values, so the 127 positive levels span 100 times the typical magnitude and typical values are rounded to one or two levels. Per-channel scales, separate handling of outlier features, or methods that migrate the outliers into the weights avoid this.
16. The server batches requests with whatever traffic is present, and kernels whose reduction order depends on the batch size give slightly different logits; a near-tie between two tokens then flips, and the texts diverge from there.

## Interview questions

**L2. What is machine epsilon?** The gap between 1 and the next larger representable number. Half of it, the unit roundoff, bounds the relative error of rounding: about 1.1 × 10⁻¹⁶ in float64 and 6 × 10⁻⁸ in float32.

**L2. float16 or bfloat16 for training?** bfloat16 has float32's exponent range, so gradients and activations neither overflow nor underflow and no loss scaling is needed; float16 has three more bits of precision but a maximum of 65,504 and needs loss scaling. Modern training usually picks bfloat16, with float32 accumulation and master weights.

**L2. Why does every softmax implementation subtract the maximum?** exp overflows for logits above about 709 in float64 and 88 in float32. Subtracting the maximum cancels mathematically and keeps every exponent at most 0.

**L3. What is the difference between conditioning and stability?** Conditioning is a property of the problem: how sensitive the exact answer is to its inputs. Stability is a property of the algorithm: whether it adds error beyond that. A stable algorithm on an ill-conditioned problem still gives inaccurate answers, with error about κ times the unit roundoff.

**L3. Why should you never invert a matrix to solve a system?** The inverse costs more, and x = inv(A)b is less accurate than a factorization-based solve; in the Python layer it was 7 to 30 times less accurate. Factorizations can also be reused for many right-hand sides.

**L4. What does backward stable mean?** The computed answer is the exact answer for an input perturbed by a small multiple of the unit roundoff. Combined with the condition number it bounds the forward error.

**L5. Walk through mixed-precision training.** Keep float32 master weights and optimizer states; cast weights to 16 bits for the forward and backward passes; multiply in 16 bits with float32 accumulation; keep reductions, normalization and the loss in float32; with float16, scale the loss dynamically; update the float32 master weights.

**L5. Why is quantizing large language models hard?** A few activation features are much larger than the rest, so a shared scale wastes almost all quantization levels, and rounding errors compound through many layers. Per-channel or per-group scales, outlier handling and error-compensating methods such as GPTQ address this.

**L5. Where does non-determinism in training and inference come from?** From changes in the order of floating-point reductions: atomic additions in parallel kernels, different algorithm choices, and, in serving, kernels whose reduction order depends on the batch size.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2–L3 | David Goldberg, ["What Every Computer Scientist Should Know About Floating-Point Arithmetic"](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html) (1991) | The classic introduction to IEEE arithmetic, rounding and cancellation |
| L3–L4 | Nick Higham, ["What Is Backward Error?"](https://nhigham.com/2020/03/25/what-is-backward-error/) (2020) | A short, precise introduction by the author of the standard reference on rounding error analysis |
| L5 | Paulius Micikevicius et al., ["Mixed Precision Training"](https://arxiv.org/abs/1710.03740) (2018) | Master weights, float32 accumulation and loss scaling |
| L5 | Paulius Micikevicius et al., ["FP8 Formats for Deep Learning"](https://arxiv.org/abs/2209.05433) (2022) | The E4M3 and E5M2 formats and how to scale tensors into them |
| L5 | Tri Dao et al., ["FlashAttention"](https://arxiv.org/abs/2205.14135) (2022) | Exact attention computed block by block with an online softmax |
| L5 | Horace He and Thinking Machines Lab, ["Defeating Nondeterminism in LLM Inference"](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/) (2025) | Where run-to-run differences really come from in model serving |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.11 High-dimensional geometry](11-high-dimensional-geometry.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
