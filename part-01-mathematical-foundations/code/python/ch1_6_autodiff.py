"""Chapter 1.6 Automatic differentiation: forward mode, reverse mode and checkpointing from scratch.

Run:  python3 ch1_6_autodiff.py
Tested with Python 3.15.2, NumPy 2.5.5 and SymPy 1.14.0 (SymPy only for section 3b).
"""
import math
import time
import tracemalloc

import numpy as np

# --- 1. Forward mode: dual numbers ------------------------------------------------------


class Dual:
    """A number val + dot*eps with eps**2 = 0. Carries a value and one directional derivative."""

    __slots__ = ("val", "dot")

    def __init__(self, val, dot=0.0):
        self.val, self.dot = float(val), float(dot)

    @staticmethod
    def lift(o):
        return o if isinstance(o, Dual) else Dual(o)

    def __add__(self, o):
        o = Dual.lift(o)
        return Dual(self.val + o.val, self.dot + o.dot)

    __radd__ = __add__

    def __sub__(self, o):
        o = Dual.lift(o)
        return Dual(self.val - o.val, self.dot - o.dot)

    def __rsub__(self, o):
        return Dual.lift(o) - self

    def __neg__(self):
        return Dual(-self.val, -self.dot)

    def __mul__(self, o):
        o = Dual.lift(o)
        return Dual(self.val * o.val, self.dot * o.val + self.val * o.dot)

    __rmul__ = __mul__

    def __truediv__(self, o):
        o = Dual.lift(o)
        return Dual(self.val / o.val, (self.dot * o.val - self.val * o.dot) / o.val**2)

    def __rtruediv__(self, o):
        return Dual.lift(o) / self


# --- 2. Reverse mode: values recorded on a tape --------------------------------------


class Value:
    """A scalar that remembers how it was computed: its parents and the local partial derivatives."""

    __slots__ = ("val", "grad", "parents", "op", "index")
    created = 0                                          # creation order = a topological order of the graph

    def __init__(self, val, parents=(), op="input"):
        self.val, self.grad, self.parents, self.op = float(val), 0.0, parents, op
        self.index = Value.created
        Value.created += 1

    @staticmethod
    def lift(o):
        return o if isinstance(o, Value) else Value(o, op="const")

    def __add__(self, o):
        o = Value.lift(o)
        return Value(self.val + o.val, ((self, 1.0), (o, 1.0)), "add")

    __radd__ = __add__

    def __sub__(self, o):
        o = Value.lift(o)
        return Value(self.val - o.val, ((self, 1.0), (o, -1.0)), "sub")

    def __rsub__(self, o):
        return Value.lift(o) - self

    def __neg__(self):
        return Value(-self.val, ((self, -1.0),), "neg")

    def __mul__(self, o):
        o = Value.lift(o)
        return Value(self.val * o.val, ((self, o.val), (o, self.val)), "mul")

    __rmul__ = __mul__

    def __truediv__(self, o):
        o = Value.lift(o)
        return Value(self.val / o.val, ((self, 1.0 / o.val), (o, -self.val / o.val**2)), "div")

    def __rtruediv__(self, o):
        return Value.lift(o) / self

    def tape(self):
        """Every node this value depends on, in the order it was created."""
        seen, stack = {id(self): self}, [self]
        while stack:
            for parent, _ in stack.pop().parents:
                if id(parent) not in seen:
                    seen[id(parent)] = parent
                    stack.append(parent)
        return sorted(seen.values(), key=lambda v: v.index)

    def backward(self):
        """Fill .grad of every node with d(self)/d(node): one sweep over the tape in reverse."""
        nodes = self.tape()
        for node in nodes:
            node.grad = 0.0
        self.grad = 1.0
        for node in reversed(nodes):
            for parent, local in node.parents:
                parent.grad += local * node.grad        # adjoint accumulation
        return nodes


# Elementary functions that work on floats, Duals and Values alike.

def _unary(x, f, df, name):
    if isinstance(x, Value):
        return Value(f(x.val), ((x, df(x.val)),), name)
    if isinstance(x, Dual):
        return Dual(f(x.val), df(x.val) * x.dot)
    return f(x)


def sin(x):
    return _unary(x, math.sin, math.cos, "sin")


def log(x):
    return _unary(x, math.log, lambda v: 1.0 / v, "log")


def exp(x):
    return _unary(x, math.exp, math.exp, "exp")


def tanh(x):
    return _unary(x, math.tanh, lambda v: 1.0 - math.tanh(v) ** 2, "tanh")


# --- 3. One function, three ways to differentiate it ----------------------------------


def f_example(x1, x2):
    return log(x1) + x1 * x2 - sin(x2)


x1, x2 = 2.0, 5.0
exact = (1 / x1 + x2, x1 - math.cos(x2))
fwd = (f_example(Dual(x1, 1), Dual(x2, 0)).dot, f_example(Dual(x1, 0), Dual(x2, 1)).dot)
v1, v2 = Value(x1), Value(x2)
out = f_example(v1, v2)
nodes = out.backward()
h = 1e-6
num = ((f_example(x1 + h, x2) - f_example(x1 - h, x2)) / (2 * h),
       (f_example(x1, x2 + h) - f_example(x1, x2 - h)) / (2 * h))
print(f"f(x1, x2) = log(x1) + x1*x2 - sin(x2) at ({x1}, {x2}): f = {out.val:.4f}")
print(f"  exact gradient         ({exact[0]:.6f}, {exact[1]:.6f})")
print(f"  forward mode, 2 passes ({fwd[0]:.6f}, {fwd[1]:.6f})")
print(f"  reverse mode, 1 pass   ({v1.grad:.6f}, {v2.grad:.6f})")
print(f"  central differences    ({num[0]:.6f}, {num[1]:.6f})")
print("\nthe tape (creation order), with each node's value and adjoint d f / d node:")
name = {id(n): f"v{i + 1}" for i, n in enumerate(nodes)}
for n in nodes:
    args = ", ".join(name[id(p)] for p, _ in n.parents)
    rhs = f"{n.op}({args})" if args else "input"
    print(f"  {name[id(n)]} = {rhs:<12} value {n.val:9.4f}   adjoint {n.grad:8.4f}")

# --- 3b. Why not symbolic differentiation: expression swell -----------------------------
import sympy as sp  # noqa: E402  (only this section needs SymPy)

x_sym = sp.symbols("x")
expr, prog = x_sym, Value(0.7)
print("\nf_k = f_(k-1) * sin(f_(k-1)), f_0 = x: size of the symbolic derivative vs the program")
print("  k   operations in the program   operations in d f_k / dx (SymPy)   tape entries")
for k in range(1, 7):
    expr = sp.sin(expr) * expr
    prog = sin(prog) * prog
    print(f"  {k}   {2 * k:25d}   {sp.count_ops(sp.diff(expr, x_sym)):32d}   {len(prog.tape()):12d}")

# --- 4. Cost: forward mode needs n passes for a gradient, reverse mode one ------------


def f_many(xs):
    """A scalar function of n inputs: a chain of couplings plus a global term."""
    s = 0.0
    for a, b in zip(xs, xs[1:]):
        s = s + tanh(a * b)
    total = xs[0]
    for x in xs[1:]:
        total = total + x
    return s + total * total / len(xs)


rng = np.random.default_rng(0)
xs = [float(v) for v in rng.normal(size=10)]
vals = [Value(v) for v in xs]
f_many(vals).backward()
g_rev = np.array([v.grad for v in vals])
g_fwd = np.array([f_many([Dual(v, 1.0 if j == i else 0.0) for j, v in enumerate(xs)]).dot for i in range(len(xs))])
g_num = np.array([(f_many(xs[:i] + [xs[i] + h] + xs[i + 1:]) - f_many(xs[:i] + [xs[i] - h] + xs[i + 1:])) / (2 * h)
                  for i in range(len(xs))])
print(f"\nf_many with n = 10: |reverse - forward| = {np.abs(g_rev - g_fwd).max():.1e}, "
      f"|reverse - central differences| = {np.abs(g_rev - g_num).max():.1e}")


def best(fn, reps=3):
    t = []
    for _ in range(reps):
        s = time.perf_counter()
        fn()
        t.append(time.perf_counter() - s)
    return min(t)


def reverse_grad(xs):
    vals = [Value(v) for v in xs]
    f_many(vals).backward()
    return [v.grad for v in vals]


def forward_grad(xs):
    return [f_many([Dual(v, 1.0 if j == i else 0.0) for j, v in enumerate(xs)]).dot for i in range(len(xs))]


print("\ncost of a full gradient, as a multiple of one plain evaluation of f")
print("      n   plain (ms)   reverse / plain   forward / plain")
for n in [10, 30, 100, 300, 1000]:
    xs = [float(v) for v in rng.normal(size=n)]
    t_plain = best(lambda: f_many(xs), reps=7)
    t_rev = best(lambda: reverse_grad(xs))
    t_fwd = best(lambda: forward_grad(xs), reps=1 if n >= 300 else 3)
    print(f"  {n:5d}   {t_plain * 1e3:9.3f}   {t_rev / t_plain:15.1f}   {t_fwd / t_plain:15.1f}")

# --- 5. The engine trains a network: a 2-4-1 tanh network on XOR -----------------------
rng_py = np.random.default_rng(1)
W1 = [[Value(rng_py.normal()) for _ in range(4)] for _ in range(2)]
b1 = [Value(0.0) for _ in range(4)]
W2 = [Value(rng_py.normal()) for _ in range(4)]
b2 = Value(0.0)
params = [w for row in W1 for w in row] + b1 + W2 + [b2]
data = [((0.0, 0.0), 0.0), ((0.0, 1.0), 1.0), ((1.0, 0.0), 1.0), ((1.0, 1.0), 0.0)]


def predict(x):
    hidden = [tanh(x[0] * W1[0][j] + x[1] * W1[1][j] + b1[j]) for j in range(4)]
    z = sum((hj * w for hj, w in zip(hidden, W2)), b2)
    return 1.0 / (1.0 + exp(-z))


print("\ntraining a 2-4-1 network on XOR with the reverse-mode engine (binary cross-entropy, lr 0.5)")
for step in range(1001):
    loss = sum(-(y * log(predict(x)) + (1 - y) * log(1 - predict(x))) for x, y in data) / len(data)
    loss.backward()
    if step % 200 == 0:
        print(f"  step {step:4d}: loss {loss.val:.4f}")
    for p in params:
        p.val -= 0.5 * p.grad
print("  predictions:", ", ".join(f"{x} -> {predict(x).val:.3f}" for x, _ in data))
print(f"  nodes on the tape for one loss evaluation: {len(loss.tape())}")

# --- 6. Checkpointing: trade recomputation for memory in a deep chain ------------------
L, batch, width = 64, 1024, 128
nrng = np.random.default_rng(2)
Ws = [nrng.normal(size=(width, width)) / math.sqrt(width) for _ in range(L)]
x0 = nrng.normal(size=(batch, width))


def layer(h, W):
    return np.tanh(h @ W)


def backward_segment(hs, start, g, dWs):
    """Backpropagate through layers start..start+len(hs)-2, given their stored activations hs."""
    for j in range(len(hs) - 2, -1, -1):
        dpre = g * (1.0 - hs[j + 1] ** 2)
        dWs[start + j] = hs[j].T @ dpre
        g = dpre @ Ws[start + j].T
    return g


def grads_checkpointed(k):
    """Gradients of 0.5*||h_L||^2 keeping only every k-th activation; returns (grads, layer evaluations)."""
    ckpt, h, evals = {0: x0}, x0, 0
    for l in range(L):
        h = layer(h, Ws[l])
        evals += 1
        if (l + 1) % k == 0:
            ckpt[l + 1] = h
    g, dWs = h, [None] * L                                  # dL/dh_L = h_L
    for start in range(L - k, -1, -k):
        hs = [ckpt[start]]
        for l in range(start, start + k - 1):               # recompute the segment's interior
            hs.append(layer(hs[-1], Ws[l]))
            evals += 1
        hs.append(ckpt[start + k])
        g = backward_segment(hs, start, g, dWs)
        if start + k < L:
            del ckpt[start + k]                             # this checkpoint is no longer needed
    return dWs, evals


print(f"\ncheckpointing a chain of {L} tanh layers, batch {batch}, width {width} "
      f"(one activation = {batch * width * 8 / 2**20:.1f} MiB)")
print("     k   stored at peak   measured peak (MiB)   layer evaluations   time (ms)   max |grad - reference|")
reference = None
for k in [1, 2, 4, 8, 16, 32, 64]:
    elapsed = best(lambda: grads_checkpointed(k))           # timed without tracing, best of 3
    tracemalloc.start()                                      # then one traced run for the memory peak
    dWs, evals = grads_checkpointed(k)
    peak = tracemalloc.get_traced_memory()[1] / 2**20
    tracemalloc.stop()
    if reference is None:
        reference = dWs
    diff = max(np.abs(a - b).max() for a, b in zip(dWs, reference))
    stored = L // k + 1 + (k - 1)
    print(f"  {k:4d}   {stored:14d}   {peak:19.1f}   {evals:17d}   {elapsed * 1e3:9.1f}   {diff:.1e}")

# --- 7. A classic pitfall: NaN gradients through a masked branch ------------------------
x = np.array([-1.0, 0.0, 4.0])
upstream = np.ones_like(x)
with np.errstate(invalid="ignore", divide="ignore"):
    # y = where(x > 0, sqrt(x), 0). The backward pass of `where` sends 0 to the unused branch,
    # then the backward pass of sqrt multiplies that 0 by 0.5 / sqrt(x), which is nan or inf.
    naive = (upstream * (x > 0)) * (0.5 / np.sqrt(x))
    x_safe = np.where(x > 0, x, 1.0)                        # the "double where" fix
    fixed = (upstream * (x > 0)) * (0.5 / np.sqrt(x_safe))
print(f"\nd/dx where(x > 0, sqrt(x), 0) at x = {x}: naive {naive}, with a safe input {fixed}")
