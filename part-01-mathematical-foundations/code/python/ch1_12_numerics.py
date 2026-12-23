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
