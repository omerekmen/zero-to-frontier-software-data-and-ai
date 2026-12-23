# 1.6 Automatic differentiation

[Contents](../README.md) · [Part I](README.md) · [← 1.5 Matrix calculus](05-matrix-calculus.md) · [1.7 Probability →](07-probability.md) · [Code](code/)

Chapter [1.5](05-matrix-calculus.md) derived gradients by hand. Nobody trains a model that way. Every framework computes gradients by *automatic differentiation* (autodiff), which applies the chain rule to the program itself, one elementary operation at a time, and returns derivatives that are exact up to rounding. This chapter builds both of autodiff's modes from scratch, in Python and in Rust. It shows why training always uses reverse mode, what that choice costs in memory, and how checkpointing buys the memory back.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | Big idea, three ways to differentiate | Explain what autodiff computes, how it differs from numerical and symbolic differentiation, and why frameworks run it backwards |
| L3 | + Forward mode, reverse mode, Python | Trace both modes by hand on a small graph, write a working reverse-mode engine, and check any gradient it produces |
| L4 | + Theory, Rust | State the cheap-gradient principle and its memory cost, compute Hessian–vector products, and implement a tape with generic code |
| L5 | + Architecture and trade-offs | Compare tape-based and tracing frameworks, plan checkpointing against a memory budget, and write custom gradients without NaNs |

Prerequisites: chapter [1.4](04-calculus.md) (the chain rule and finite differences) for L2 and L3; chapter [1.5](05-matrix-calculus.md) (vector–Jacobian products) for L4 and L5.

## [L2] The big idea

A program that computes a number from inputs does so through a sequence of elementary operations: additions, multiplications, logarithms, sines. The derivative of each one is known. Autodiff records the sequence as the program runs, as a graph whose nodes are the intermediate values (the *computational graph*, or *tape*), and then applies the chain rule along it. Nothing is approximated, as it is with finite differences, and no formula is built, as it is in symbolic algebra. The result is the exact derivative of what the program computed, up to floating-point rounding.

Take f(x₁, x₂) = log x₁ + x₁x₂ − sin x₂ at (2, 5). Running it creates seven values:

![One backward sweep yields both derivatives: 5.5 and 1.716. Computational graph of log x₁ + x₁x₂ − sin x₂ at (2, 5) · values from ch1_6_autodiff.py](images/06-1-one-backward-sweep-yields-both-derivatives.png)

*Computational graph of log x₁ + x₁x₂ − sin x₂ at (2, 5) · values from ch1\_6\_autodiff.py*

The backward pass gives every node an *adjoint*, the derivative of f with respect to that node. It starts from the output with adjoint 1 and moves right to left. Each node passes its adjoint back to its inputs, multiplied by the local derivative on the edge, and a node used in several places adds up what comes back. The input x₁ feeds both the logarithm and the product, so its adjoint is 1 × 0.5 + 1 × 5 = 5.5. The input x₂ feeds the product and the sine, giving 1 × 2 + (−1) × 0.284 = 1.716. Both match the derivatives taken by hand, 1/x₁ + x₂ and x₁ − cos x₂.

One backward sweep produced the derivative with respect to *every* input at once. That is the whole reason deep learning works at scale: a loss with a billion parameters gets all billion partial derivatives for the cost of a few forward passes, not a billion.

## [L2] Three ways to compute a derivative

There are three ways to get the derivative of a function given as code. Only one of them scales to training models.

| Method | How it works | Accuracy | Cost of a gradient of f: ℝⁿ → ℝ | Where it breaks |
| --- | --- | --- | --- | --- |
| Numerical (finite differences, chapter [1.4](04-calculus.md)) | Nudge each input and watch the output | About 10⁻¹⁰ at best, because rounding and truncation trade off | 2n evaluations (central differences) | Slow for many inputs; never exact |
| Symbolic (computer algebra) | Manipulate the formula with differentiation rules | Exact | Depends on the size of the derivative's formula, which can explode | Needs a closed-form formula; loops and branches are awkward |
| Automatic, forward mode | Carry a derivative alongside every value as the program runs | Exact up to rounding | n passes, one per input | Many inputs |
| Automatic, reverse mode | Record the program, then sweep it backwards accumulating adjoints | Exact up to rounding | A small constant times one evaluation, whatever n is | Memory: the record must be kept until the backward sweep |

The weakness of symbolic differentiation is *expression swell*. A program shares intermediate results, but a formula written out as a tree repeats them. Take f₀ = x and fₖ = fₖ₋₁ · sin fₖ₋₁. Computing f₆ takes 12 operations. SymPy's derivative of f₆ contains 2,048 operations, and the count roughly triples with each level. The reverse-mode tape for the same function has 13 entries: autodiff differentiates the program, sharing included, not the formula.

The weakness of finite differences is cost as well as accuracy. A gradient over n parameters needs about 2n evaluations, about 14 billion forward passes for a 7-billion-parameter model, every training step. Reverse mode needs one forward pass plus a backward pass costing about two more.

## [L3] Forward mode: dual numbers and Jacobian–vector products

Forward mode pushes derivatives through the program in the same direction as the values. The cleanest way to see it is through *dual numbers*: numbers of the form a + bε, where ε is a formal symbol with ε² = 0. Multiplying two of them,

```math
(a + b\varepsilon)(c + d\varepsilon) = ac + (ad + bc)\,\varepsilon
```

and the coefficient of ε is exactly the product rule. For any smooth function g, Taylor's theorem stops after one term because ε² = 0:

```math
g(a + b\varepsilon) = g(a) + g'(a)\, b\, \varepsilon
```

So if every input carries a value and a *tangent*, every operation can update both, and the output's tangent is a derivative. To get ∂f/∂x₁, set x₁ = 2 + 1ε (tangent 1) and x₂ = 5 + 0ε (tangent 0), and run the program:

| Node | Value | Tangent (d/dx₁) | Rule used |
| --- | --- | --- | --- |
| v₁ = x₁ | 2 | 1 | seed |
| v₂ = x₂ | 5 | 0 | seed |
| v₃ = log v₁ | 0.6931 | 0.5 | v̇₃ = v̇₁ / v₁ |
| v₄ = v₁v₂ | 10 | 5 | v̇₄ = v̇₁v₂ + v₁v̇₂ |
| v₅ = v₃ + v₄ | 10.6931 | 5.5 | v̇₅ = v̇₃ + v̇₄ |
| v₆ = sin v₂ | −0.9589 | 0 | v̇₆ = cos(v₂) v̇₂ |
| f = v₅ − v₆ | 11.6521 | 5.5 | ḟ = v̇₅ − v̇₆ |

The tangent of f is 5.5 = ∂f/∂x₁. A second pass, seeded with tangents (0, 1), gives ∂f/∂x₂ = 1.7163.

In general, seeding the inputs with a direction **u** makes one forward pass compute the *Jacobian–vector product* J**u**, the directional derivative of every output along **u**. Each pass costs a small constant times one evaluation and stores nothing: values and tangents flow forward and are discarded. But the full Jacobian of a function with n inputs needs n passes, and the gradient of a loss is the Jacobian of a function with n inputs and one output. Forward mode is the right tool for the opposite shape: few inputs and many outputs, such as the sensitivity of a whole simulation to one physical parameter, or as the inner step of a Hessian–vector product (L4).

## [L3] Reverse mode: the tape, adjoints and vector–Jacobian products

Reverse mode runs in two passes.

1. **Forward pass.** Evaluate the program and record every operation on a *tape*, in order: which values it read, the value it produced, and the local partial derivatives (or what is needed to compute them later). The tape is also called a *Wengert list*, after R. E. Wengert's 1964 paper on automatic derivative evaluation.
2. **Backward pass.** Give every node an adjoint v̄ = ∂f/∂v, initially 0, and set the output's adjoint to 1. Walk the tape from the end to the start. At each node, add its adjoint times each local partial into its parents' adjoints: v̄ₚ += v̄ · ∂v/∂vₚ.

On the running example the backward pass reads:

| Step | Node | Adjoint | Computation |
| --- | --- | --- | --- |
| 1 | f | 1 | seed |
| 2 | v₆ = sin v₂ | −1 | f̄ · ∂f/∂v₆ = 1 · (−1) |
| 3 | v₅ = v₃ + v₄ | 1 | f̄ · ∂f/∂v₅ = 1 · 1 |
| 4 | v₄ = v₁v₂ | 1 | v̄₅ · 1 |
| 5 | v₃ = log v₁ | 1 | v̄₅ · 1 |
| 6 | v₂ = x₂ | 1.7163 | v̄₄ · v₁ + v̄₆ · cos v₂ = 2 − 0.2837 |
| 7 | v₁ = x₁ | 5.5 | v̄₃ · (1/v₁) + v̄₄ · v₂ = 0.5 + 5 |

Three details make or break an implementation.

- **Order.** A node's adjoint is complete only when every node that used it has been processed, so the sweep must follow a reverse topological order. The order in which the forward pass created the nodes is always a valid topological order, which is why a tape is the natural data structure.
- **Accumulation.** A value used in k places receives k contributions, so adjoints are *added* to (+=), never assigned. Forgetting this is the classic bug in a hand-written engine: x₁ above would get 0.5 or 5 instead of 5.5.
- **Zeroing.** Because adjoints accumulate, they must be reset before each backward pass. PyTorch leaves this to the user (`optimizer.zero_grad()`), which is also what makes gradient accumulation over several micro-batches possible.

In general, seeding the output adjoints with a vector **w** makes one backward sweep compute the *vector–Jacobian product* **w**ᵀJ: one combination of the Jacobian's rows per sweep, where forward mode gives one column per pass. A scalar loss has a one-row Jacobian, which *is* the gradient, so one sweep is enough. The backward pass does a constant amount of work per recorded operation, so its cost is a small multiple of the forward pass. The price is memory: every value a local derivative needs must stay alive until the sweep reaches it.

## [L3] Python: both modes from scratch, checked and timed

The script implements forward mode as a `Dual` class and reverse mode as a `Value` class that records its parents and local partial derivatives. The elementary functions `sin`, `log`, `exp` and `tanh` accept floats, duals and values alike, so each test function is written once and differentiated three ways. The script checks both modes against the exact gradient and central differences, measures expression swell, times both modes as the number of inputs grows, and trains a small network with the reverse-mode engine. It also runs the checkpointing and NaN experiments discussed in the L5 layer. It needs NumPy and SymPy and takes about four seconds on the test machine.

```python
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
```

Output:

```text
f(x1, x2) = log(x1) + x1*x2 - sin(x2) at (2.0, 5.0): f = 11.6521
  exact gradient         (5.500000, 1.716338)
  forward mode, 2 passes (5.500000, 1.716338)
  reverse mode, 1 pass   (5.500000, 1.716338)
  central differences    (5.500000, 1.716338)

the tape (creation order), with each node's value and adjoint d f / d node:
  v1 = input        value    2.0000   adjoint   5.5000
  v2 = input        value    5.0000   adjoint   1.7163
  v3 = log(v1)      value    0.6931   adjoint   1.0000
  v4 = mul(v1, v2)  value   10.0000   adjoint   1.0000
  v5 = add(v3, v4)  value   10.6931   adjoint   1.0000
  v6 = sin(v2)      value   -0.9589   adjoint  -1.0000
  v7 = sub(v5, v6)  value   11.6521   adjoint   1.0000

f_k = f_(k-1) * sin(f_(k-1)), f_0 = x: size of the symbolic derivative vs the program
  k   operations in the program   operations in d f_k / dx (SymPy)   tape entries
  1                           2                                  4              3
  2                           4                                 24              5
  3                           6                                 88              7
  4                           8                                272              9
  5                          10                                768             11
  6                          12                               2048             13

f_many with n = 10: |reverse - forward| = 1.1e-16, |reverse - central differences| = 1.6e-10

cost of a full gradient, as a multiple of one plain evaluation of f
      n   plain (ms)   reverse / plain   forward / plain
     10       0.002              31.9              49.2
     30       0.006              32.2             137.1
    100       0.019              23.8             489.9
    300       0.054              27.0            1578.7
   1000       0.171              30.4            5526.2

training a 2-4-1 network on XOR with the reverse-mode engine (binary cross-entropy, lr 0.5)
  step    0: loss 0.6712
  step  200: loss 0.0379
  step  400: loss 0.0149
  step  600: loss 0.0092
  step  800: loss 0.0066
  step 1000: loss 0.0051
  predictions: (0.0, 0.0) -> 0.001, (0.0, 1.0) -> 0.994, (1.0, 0.0) -> 0.994, (1.0, 1.0) -> 0.008
  nodes on the tape for one loss evaluation: 400

checkpointing a chain of 64 tanh layers, batch 1024, width 128 (one activation = 1.0 MiB)
     k   stored at peak   measured peak (MiB)   layer evaluations   time (ms)   max |grad - reference|
     1               65                  67.3                  64       167.5   0.0e+00
     2               34                  38.4                  96       191.3   0.0e+00
     4               20                  24.9                 112       170.6   0.0e+00
     8               16                  21.9                 120       157.2   0.0e+00
    16               20                  29.9                 124       158.2   0.0e+00
    32               34                  45.9                 126       201.5   0.0e+00
    64               65                  75.9                 127       230.7   0.0e+00

d/dx where(x > 0, sqrt(x), 0) at x = [-1.  0.  4.]: naive [ nan  nan 0.25], with a safe input [0.   0.   0.25]
```

![A full gradient costs about 30 evaluations in reverse mode, whatever n is. ch1_6_autodiff.py, section 4 · best of 3 runs (1 run for forward mode at n ≥ 300) · 2-core Xeon, 2.1 GHz](images/06-2-a-full-gradient-costs-about-30.png)

*ch1\_6\_autodiff.py, section 4 · best of 3 runs (1 run for forward mode at n ≥ 300) · 2-core Xeon, 2.1 GHz*

**Reading it.** All four methods agree to six decimals on the running example, and the printed tape is the diagram in the L2 layer, value for value and adjoint for adjoint. On f\_many the two modes agree to 10⁻¹⁶, a single rounding, and central differences are off by 1.6 × 10⁻¹⁰, the accuracy chapter [1.4](04-calculus.md) predicts. The timing shows the asymmetry that decides how networks are trained. Reverse mode stays between 22 and 34 plain evaluations from 10 to 1,000 inputs, while forward mode grows in proportion to n, about 5n here. The constant of about 30 is far above the theoretical bound of 5 (L4) because every recorded scalar operation allocates a Python object. Real frameworks avoid that overhead by recording whole tensor operations, each one doing millions of multiplications. Finally, the same 90-line engine trains a small network: XOR, which no linear model can fit, reaches loss 0.0051. The engine rebuilds the 400-node graph at every step, which is exactly how PyTorch works (define-by-run).

## [L4] Theory: the chain rule on a graph and what it costs

### Two orders for one product

Write the program as a sequence of elementary steps, each a function of earlier values, vᵢ = φᵢ(vⱼ : j ∈ pa(i)). Each step has a sparse elementary Jacobian Jᵢ, and by the chain rule the Jacobian of the whole program is their product, J = Jₗ ⋯ J₂J₁. The two modes are the two ways to multiply it by a vector:

```math
\text{forward: } J\mathbf{u} = J_L\big(\cdots\big(J_2 (J_1 \mathbf{u})\big)\big) \qquad \text{reverse: } \mathbf{w}^\top J = \big(\big((\mathbf{w}^\top J_L) \cdots\big) J_2\big) J_1
```

In coordinates, forward mode computes v̇ᵢ = Σⱼ∈pa(i) (∂φᵢ/∂vⱼ) v̇ⱼ in program order, and reverse mode computes v̄ⱼ = Σᵢ:ⱼ∈pa(i) v̄ᵢ (∂φᵢ/∂vⱼ) in reverse order. Both are exact; they differ only in how the brackets fall. Mixed bracketings exist too, and choosing the cheapest way to accumulate a full Jacobian is a hard combinatorial problem: Naumann (2008) proved optimal Jacobian accumulation NP-complete. Practice settles for forward, reverse, or a split between them.

### The cheap-gradient principle

Each elementary operation in the backward sweep does a fixed amount of work: it reads its adjoint, multiplies by at most a couple of local partials and adds into its parents. So the gradient of a scalar function costs a constant multiple of evaluating the function, *independent of the number of inputs*. Baur and Strassen (1983) proved the sharp version for rational functions: all partial derivatives can be computed with at most five times as many arithmetic operations as the function itself. Griewank and Walther's *Evaluating Derivatives* extends the bound to general programs. In dense tensor code the backward pass costs about two forward passes (chapter [1.5](05-matrix-calculus.md)). A scalar tape like the ones in this chapter pays far more per operation in bookkeeping, but its ratio still does not grow with n. Forward mode, by contrast, needs n passes, so the ratio between the two grows linearly with n, exactly the shape of the chart in the Python layer.

### The memory price and checkpointing

The backward sweep consumes the tape in the reverse of the order it was written, so reverse mode must keep every intermediate value that a local derivative needs. Memory therefore grows with the length of the computation: for a network of L layers, L sets of activations. *Checkpointing* trades time for that memory. Keep only every k-th activation during the forward pass. During the backward pass, recompute each segment of k layers from its checkpoint just before it is needed. At the peak, memory holds about L/k checkpoints plus one segment of k activations, which is smallest at k = √L. The recomputation costs at most one extra forward pass. This is the scheme of Chen and colleagues (2016) for training deep networks with sublinear memory. Applied recursively, checkpointing gets memory down to O(log L) at a recomputation cost of O(L log L). Griewank's binomial schedule (the *revolve* algorithm) is optimal for a given number of checkpoints.

The Python layer measures this on a chain of 64 tanh layers. Storing everything holds 65 activations, a measured peak of 67.3 MiB. With k = 8 = √64 it holds 16, a peak of 21.9 MiB. The price is 56 recomputed layers, 0.9 of a forward pass; on this machine the extra work hardly showed in the time, 134 to 168 ms per step without checkpointing against 157 to 176 ms with it. The gradients agree bit for bit, because recomputation repeats exactly the same floating-point operations.

### Second derivatives without the Hessian

The Hessian–vector product H**v** is the directional derivative of the gradient along **v**: H**v** = ∇(∇f · **v**). Run the reverse-mode gradient computation on dual numbers whose tangents are seeded with **v** (*forward-over-reverse*), and the tangents of the resulting gradient are H**v**. By the cheap-gradient principle this costs a small multiple of one gradient, whatever n is, and never forms the n × n Hessian (Pearlmutter, 1994). Hessian–vector products drive Newton–conjugate-gradient methods and curvature estimates: the largest Hessian eigenvalue, which limits the stable learning rate (chapter [1.4](04-calculus.md)), comes from power iteration on H**v** (chapter [1.3](03-linear-algebra-in-depth.md)). The full Hessian needs n of them.

### What autodiff differentiates

Autodiff differentiates the program, not the mathematical function it computes. At points where an operation is not differentiable, frameworks pick a value: PyTorch and JAX define the derivative of ReLU at 0 as 0. Two programs for the same function can then disagree there. relu(x) − relu(−x) equals x everywhere, yet its automatic derivative at 0 is 0 rather than 1. Bolte and Pauwels (2020) give a model of what autodiff computes for such nonsmooth programs. They show that the spurious values sit on a set of measure zero, which gradient methods with random initialization avoid with probability one. In practice this matters for gradient checks, which can fail near kinks, and for code that branches on a value's sign.

## [L4] Rust: a tape, dual numbers and functions written once

The crate `autodiff` has no dependencies. Its design turns on one trait. `Scalar` lists the operations a differentiable function may use, and three types implement it: `f64` for plain evaluation, `Dual` for forward mode and `Var` for reverse mode. A function such as `rosenbrock` is written once, generically, and the compiler produces a separate, fully optimized version for each type. The tape is a `Vec` of 32-byte nodes inside a `RefCell`, so that a `Var` can be a small `Copy` handle and operators can append to the tape through a shared reference. Each `Var<'t>` borrows its tape for the lifetime `'t`, so the compiler rejects any use of a variable after its tape is gone. Rust 1.100.1, edition 2024.

```rust
//! Chapter 1.6: automatic differentiation from scratch.
//!
//! Reverse mode records every operation on a tape (a Wengert list) and sweeps it
//! backwards once to get the whole gradient. Forward mode carries a dual number
//! through the computation and yields one directional derivative per pass.
//! Functions are written once, generically over [`Scalar`], and run unchanged on
//! `f64`, [`Dual`] and [`Var`].

use std::cell::RefCell;
use std::ops::{Add, Div, Mul, Neg, Sub};

/// The arithmetic a differentiable function may use.
pub trait Scalar:
    Copy
    + Add<Output = Self>
    + Sub<Output = Self>
    + Mul<Output = Self>
    + Div<Output = Self>
    + Neg<Output = Self>
{
    /// A constant of the same kind as `self` (for a `Var`, a new leaf on the same tape).
    fn constant(&self, c: f64) -> Self;
    fn sin(self) -> Self;
    fn exp(self) -> Self;
    fn ln(self) -> Self;
    fn tanh(self) -> Self;
    fn value(&self) -> f64;
}

impl Scalar for f64 {
    fn constant(&self, c: f64) -> Self {
        c
    }
    fn sin(self) -> Self {
        f64::sin(self)
    }
    fn exp(self) -> Self {
        f64::exp(self)
    }
    fn ln(self) -> Self {
        f64::ln(self)
    }
    fn tanh(self) -> Self {
        f64::tanh(self)
    }
    fn value(&self) -> f64 {
        *self
    }
}

// ---------------------------------------------------------------------------
// Forward mode
// ---------------------------------------------------------------------------

/// A dual number `val + dot * eps` with `eps * eps = 0`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Dual {
    pub val: f64,
    pub dot: f64,
}

impl Add for Dual {
    type Output = Dual;
    fn add(self, o: Dual) -> Dual {
        Dual {
            val: self.val + o.val,
            dot: self.dot + o.dot,
        }
    }
}
impl Sub for Dual {
    type Output = Dual;
    fn sub(self, o: Dual) -> Dual {
        Dual {
            val: self.val - o.val,
            dot: self.dot - o.dot,
        }
    }
}
impl Mul for Dual {
    type Output = Dual;
    fn mul(self, o: Dual) -> Dual {
        Dual {
            val: self.val * o.val,
            dot: self.dot * o.val + self.val * o.dot,
        }
    }
}
impl Div for Dual {
    type Output = Dual;
    fn div(self, o: Dual) -> Dual {
        Dual {
            val: self.val / o.val,
            dot: (self.dot * o.val - self.val * o.dot) / (o.val * o.val),
        }
    }
}
impl Neg for Dual {
    type Output = Dual;
    fn neg(self) -> Dual {
        Dual {
            val: -self.val,
            dot: -self.dot,
        }
    }
}

impl Scalar for Dual {
    fn constant(&self, c: f64) -> Self {
        Dual { val: c, dot: 0.0 }
    }
    fn sin(self) -> Self {
        Dual {
            val: self.val.sin(),
            dot: self.val.cos() * self.dot,
        }
    }
    fn exp(self) -> Self {
        let e = self.val.exp();
        Dual {
            val: e,
            dot: e * self.dot,
        }
    }
    fn ln(self) -> Self {
        Dual {
            val: self.val.ln(),
            dot: self.dot / self.val,
        }
    }
    fn tanh(self) -> Self {
        let t = self.val.tanh();
        Dual {
            val: t,
            dot: (1.0 - t * t) * self.dot,
        }
    }
    fn value(&self) -> f64 {
        self.val
    }
}

// ---------------------------------------------------------------------------
// Reverse mode
// ---------------------------------------------------------------------------

/// One recorded operation: up to two parents and the local partial derivative for each.
/// A unary operation stores its parent twice with a zero second partial; a leaf points to itself.
#[derive(Clone, Copy)]
struct Node {
    parents: [usize; 2],
    partials: [f64; 2],
}

/// The tape: every operation in the order it was performed, which is a topological order.
#[derive(Default)]
pub struct Tape {
    nodes: RefCell<Vec<Node>>,
}

impl Tape {
    pub fn new() -> Self {
        Self::default()
    }

    /// A new input variable.
    pub fn var(&self, value: f64) -> Var<'_> {
        let index = self.len();
        self.push([index, index], [0.0, 0.0]);
        Var {
            tape: self,
            index,
            value,
        }
    }

    fn push(&self, parents: [usize; 2], partials: [f64; 2]) -> usize {
        let mut nodes = self.nodes.borrow_mut();
        nodes.push(Node { parents, partials });
        nodes.len() - 1
    }

    pub fn len(&self) -> usize {
        self.nodes.borrow().len()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
}

/// A value computed on a tape. Copying a `Var` copies a handle, not the graph.
#[derive(Clone, Copy)]
pub struct Var<'t> {
    tape: &'t Tape,
    index: usize,
    value: f64,
}

/// Adjoints of every tape entry up to the output: d(output) / d(entry).
pub struct Gradient(Vec<f64>);

impl Gradient {
    /// The derivative of the output with respect to `v` (zero if the output does not depend on it).
    pub fn wrt(&self, v: &Var) -> f64 {
        self.0.get(v.index).copied().unwrap_or(0.0)
    }
}

impl<'t> Var<'t> {
    fn unary(self, value: f64, partial: f64) -> Self {
        let index = self.tape.push([self.index, self.index], [partial, 0.0]);
        Var {
            tape: self.tape,
            index,
            value,
        }
    }

    fn binary(self, other: Self, value: f64, d_self: f64, d_other: f64) -> Self {
        assert!(
            std::ptr::eq(self.tape, other.tape),
            "variables from different tapes"
        );
        let index = self.tape.push([self.index, other.index], [d_self, d_other]);
        Var {
            tape: self.tape,
            index,
            value,
        }
    }

    /// Reverse sweep: one pass over the tape, from this output back to the inputs.
    pub fn grad(&self) -> Gradient {
        let nodes = self.tape.nodes.borrow();
        let mut adjoint = vec![0.0; self.index + 1];
        adjoint[self.index] = 1.0;
        for i in (0..=self.index).rev() {
            let a = adjoint[i];
            if a == 0.0 {
                continue;
            }
            let node = nodes[i];
            for k in 0..2 {
                adjoint[node.parents[k]] += node.partials[k] * a;
            }
        }
        Gradient(adjoint)
    }
}

impl<'t> Add for Var<'t> {
    type Output = Var<'t>;
    fn add(self, o: Self) -> Self {
        self.binary(o, self.value + o.value, 1.0, 1.0)
    }
}
impl<'t> Sub for Var<'t> {
    type Output = Var<'t>;
    fn sub(self, o: Self) -> Self {
        self.binary(o, self.value - o.value, 1.0, -1.0)
    }
}
impl<'t> Mul for Var<'t> {
    type Output = Var<'t>;
    fn mul(self, o: Self) -> Self {
        self.binary(o, self.value * o.value, o.value, self.value)
    }
}
impl<'t> Div for Var<'t> {
    type Output = Var<'t>;
    fn div(self, o: Self) -> Self {
        self.binary(
            o,
            self.value / o.value,
            1.0 / o.value,
            -self.value / (o.value * o.value),
        )
    }
}
impl<'t> Neg for Var<'t> {
    type Output = Var<'t>;
    fn neg(self) -> Self {
        self.unary(-self.value, -1.0)
    }
}

impl Scalar for Var<'_> {
    fn constant(&self, c: f64) -> Self {
        self.tape.var(c)
    }
    fn sin(self) -> Self {
        self.unary(self.value.sin(), self.value.cos())
    }
    fn exp(self) -> Self {
        let e = self.value.exp();
        self.unary(e, e)
    }
    fn ln(self) -> Self {
        self.unary(self.value.ln(), 1.0 / self.value)
    }
    fn tanh(self) -> Self {
        let t = self.value.tanh();
        self.unary(t, 1.0 - t * t)
    }
    fn value(&self) -> f64 {
        self.value
    }
}

// ---------------------------------------------------------------------------
// Gradients of functions written once
// ---------------------------------------------------------------------------

/// Full gradient by reverse mode: one recorded evaluation, one backward sweep.
pub fn gradient_reverse<F>(f: F, x: &[f64]) -> Vec<f64>
where
    F: for<'t> Fn(&[Var<'t>]) -> Var<'t>,
{
    let tape = Tape::new();
    let vars: Vec<Var> = x.iter().map(|&v| tape.var(v)).collect();
    let g = f(&vars).grad();
    vars.iter().map(|v| g.wrt(v)).collect()
}

/// Full gradient by forward mode: one pass per input, seeding that input's derivative with 1.
pub fn gradient_forward<F>(f: F, x: &[f64]) -> Vec<f64>
where
    F: Fn(&[Dual]) -> Dual,
{
    (0..x.len())
        .map(|i| {
            let duals: Vec<Dual> = x
                .iter()
                .enumerate()
                .map(|(j, &v)| Dual {
                    val: v,
                    dot: if i == j { 1.0 } else { 0.0 },
                })
                .collect();
            f(&duals).dot
        })
        .collect()
}

/// The chapter's running example: log(x1) + x1 x2 - sin(x2).
pub fn example<S: Scalar>(x1: S, x2: S) -> S {
    x1.ln() + x1 * x2 - x2.sin()
}

/// The Rosenbrock function in n dimensions: sum of 100 (x[i+1] - x[i]^2)^2 + (1 - x[i])^2.
pub fn rosenbrock<S: Scalar>(x: &[S]) -> S {
    let mut total = x[0].constant(0.0);
    for w in x.windows(2) {
        let (a, b) = (w[0], w[1]);
        let t = b - a * a;
        let u = a.constant(1.0) - a;
        total = total + a.constant(100.0) * t * t + u * u;
    }
    total
}
```

The five tests (in the [code bundle](code/)) check the running example's gradient in both modes against the exact values (to 10⁻¹⁴), and that the tape records exactly 7 entries for it, one per node of the diagram. They check Rosenbrock's gradient in both modes against a hand derivation, and a function that uses every operation against central differences. A last test checks that a variable the output does not depend on, or one created after it, gets a zero derivative. All five pass, and `cargo clippy` is clean.

The example program compares the two modes on Rosenbrock in 1,000 dimensions, then minimizes the 2-D Rosenbrock function from its classic starting point:

```rust
//! Reverse vs forward mode on the running example and on Rosenbrock, then gradient descent.
//! Run with: cargo run --release

use std::hint::black_box;
use std::time::Instant;

use autodiff::{Tape, example, gradient_forward, gradient_reverse, rosenbrock};

fn best_of<T>(reps: usize, mut f: impl FnMut() -> T) -> (T, f64) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..reps {
        let start = Instant::now();
        let r = f();
        best = best.min(start.elapsed().as_secs_f64());
        out = Some(r);
    }
    (out.expect("reps > 0"), best)
}

fn main() {
    // 1. The running example, with the tape it records.
    let tape = Tape::new();
    let (x1, x2) = (tape.var(2.0), tape.var(5.0));
    let f = example(x1, x2);
    let g = f.grad();
    println!(
        "log(x1) + x1*x2 - sin(x2) at (2, 5): f = {:.4}, gradient ({:.6}, {:.6}), {} tape entries",
        autodiff::Scalar::value(&f),
        g.wrt(&x1),
        g.wrt(&x2),
        tape.len()
    );

    // 2. Rosenbrock in 1,000 dimensions: one reverse sweep against 1,000 forward passes.
    let n = 1000;
    let x: Vec<f64> = (0..n)
        .map(|i| if i % 2 == 0 { -1.2 } else { 1.0 })
        .collect();
    let (_, t_plain) = best_of(200, || black_box(rosenbrock(black_box(&x))));
    let (rev, t_rev) = best_of(20, || gradient_reverse(|v| rosenbrock(v), black_box(&x)));
    let (fwd, t_fwd) = best_of(3, || gradient_forward(rosenbrock, &x));
    let max_diff = rev
        .iter()
        .zip(&fwd)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("\nRosenbrock, n = {n}: max |reverse - forward| = {max_diff:.1e}");
    println!("  plain evaluation   {:9.2} us", t_plain * 1e6);
    println!(
        "  reverse gradient   {:9.1} us  ({:.1} x plain)",
        t_rev * 1e6,
        t_rev / t_plain
    );
    println!(
        "  forward gradient   {:9.1} us  ({:.0} x plain)",
        t_fwd * 1e6,
        t_fwd / t_plain
    );

    // 3. Gradient descent on the 2-D Rosenbrock valley from the classic start (-1.2, 1).
    //    The Hessian at the minimum (1, 1) has largest eigenvalue about 1001.6, so a step must stay
    //    below 2 / 1001.6 = 0.002 (chapter 1.4); 0.001 is safely inside.
    let mut p = vec![-1.2, 1.0];
    let lr = 0.001;
    println!("\ngradient descent on 2-D Rosenbrock, learning rate {lr}:");
    for step in 0..=40_000 {
        let grad = gradient_reverse(|v| rosenbrock(v), &p);
        if step % 10_000 == 0 {
            println!(
                "  step {step:6}: x = ({:.4}, {:.4}), f = {:.2e}",
                p[0],
                p[1],
                rosenbrock(&p)
            );
        }
        for (pi, gi) in p.iter_mut().zip(&grad) {
            *pi -= lr * gi;
        }
    }
}
```

Output:

```text
log(x1) + x1*x2 - sin(x2) at (2, 5): f = 11.6521, gradient (5.500000, 1.716338), 7 tape entries

Rosenbrock, n = 1000: max |reverse - forward| = 2.8e-14
  plain evaluation        1.05 us
  reverse gradient        64.1 us  (61.2 x plain)
  forward gradient      2007.2 us  (1915 x plain)

gradient descent on 2-D Rosenbrock, learning rate 0.001:
  step      0: x = (-1.2000, 1.0000), f = 2.42e1
  step  10000: x = (0.9924, 0.9847), f = 5.85e-5
  step  20000: x = (0.9999, 0.9997), f = 1.94e-8
  step  30000: x = (1.0000, 1.0000), f = 6.57e-12
  step  40000: x = (1.0000, 1.0000), f = 2.23e-15
```

The two modes agree to 2.8 × 10⁻¹⁴ on a 1,000-dimensional gradient. Reverse mode is about 30 times faster than forward mode here; across four runs it took 60 to 64 plain evaluations, against 1,915 to 1,996 for forward mode. The plain evaluation is so cheap (1.0 ns per term) because the compiler turns the generic code into a tight loop for `f64`, while every taped operation must write a node and borrow the `RefCell`. That bookkeeping, not arithmetic, is what a scalar tape pays for. It is also why production systems tape whole tensor operations instead. Gradient descent then walks the curved Rosenbrock valley to the minimum (1, 1), with f = 2.2 × 10⁻¹⁵ after 40,000 steps. The comment in the code explains the learning rate: the stability rule of chapter [1.4](04-calculus.md), with the largest eigenvalue of the Hessian at the minimum in place of f″.

## [L5] Architecture and trade-offs

### Three ways to build an autodiff system

| Design | How derivatives are produced | Examples | Strengths | Costs |
| --- | --- | --- | --- | --- |
| Tape, define-by-run | Operator overloading records each operation as the program runs; backward walks the record | PyTorch autograd (eager mode); Burn's autodiff backend in Rust; this chapter's engines | Any control flow of the host language; errors point at the line that caused them; easy to debug | Per-operation overhead; the graph is rebuilt every step; whole-program optimization needs an extra compiler (torch.compile) |
| Trace and transform | A function is traced into an intermediate representation; `grad`, `jvp`, `vjp` and `vmap` are program transformations that return new functions, compiled as a whole | JAX (with XLA) | Transformations compose: gradients of gradients, Jacobian–vector products of vector–Jacobian products, batching of either; operator fusion | Control flow must use structured primitives (`lax.cond`, `lax.scan`) or is unrolled at trace time; a new shape triggers recompilation; side effects are not traced |
| Source or compiler transformation | Derivative code is generated ahead of time from source code or compiler IR | Tapenade (Fortran, C); Enzyme (LLVM IR); TensorFlow 1 static graphs | Optimizes derivative code like any other code; differentiates existing numerical libraries | Less flexible; tied to a language or compiler |

The engines of this chapter are tapes at the granularity of scalars, which is why their bookkeeping dominates. Every production system records operations on whole tensors instead, so one tape entry covers millions of multiplications and the overhead becomes negligible. The mathematics does not change.

### Planning memory: activations and checkpointing

Training memory has four parts: parameters, gradients, optimizer state (two extra copies of the parameters for Adam, chapter [1.9](09-optimization.md)) and activations, the values the backward pass needs. The first three scale with the model. Activations also scale with batch size and sequence length, and in large models they are usually the biggest term. Checkpointing is the standard response, and the Python layer measures the trade-off on a chain of 64 layers:

![Checkpointing every 8 layers cuts peak memory by two-thirds for 0.9 extra forward passes. ch1_6_autodiff.py, section 6 · batch 1024, width 128, float64 · peak includes the 8 MiB of weight gradients](images/06-3-checkpointing-every-8-layers-cuts-peak.png)

*ch1\_6\_autodiff.py, section 6 · batch 1024, width 128, float64 · peak includes the 8 MiB of weight gradients*

The curve has a clear knee. Storing every eighth activation brings the peak from 67.3 MiB to 21.9 MiB for 56 recomputed layers. Spacings beyond √L are strictly worse, because the segment being recomputed then needs more memory than the checkpoints saved. Frameworks expose this as `torch.utils.checkpoint` and `jax.checkpoint` (also called `remat`), usually applied per transformer block. Better still is *selective* recomputation. Elementwise operations and the attention softmax are cheap to recompute but produce large tensors, while matrix products are expensive to recompute but produce small ones. So a policy saves the products and recomputes the rest. Korthikanti and colleagues (2022) report that this, combined with sequence parallelism, cut activation memory by 5× and the time overhead of recomputation by over 90% for large transformers.

### Custom gradients

Every framework lets you replace the derivative of a function with your own: `torch.autograd.Function` with `forward` and `backward`, or `jax.custom_vjp` and `jax.custom_jvp`. There are four legitimate reasons. One is numerical stability: a fused log-sum-exp or softmax-cross-entropy whose separately differentiated parts would overflow. Another is efficiency: a fused kernel that recomputes instead of storing, as FlashAttention does (chapter [1.5](05-matrix-calculus.md)). A third is a deliberate surrogate, such as the straight-through estimator, which treats rounding as the identity in the backward pass so that quantized models can be trained. The last is to stop gradients on purpose, as with `stop_gradient` on the target network in reinforcement learning. Each custom rule needs a test against finite differences (`torch.autograd.gradcheck`, `jax.test_util.check_grads`), because autodiff will trust it blindly.

### Pitfalls that cost days

- **NaN from a branch that was not taken.** For y = where(x > 0, √x, 0), the backward pass of `where` sends a zero to the unused branch. The backward pass of √x then multiplies that zero by 1/(2√x), which is NaN for x < 0 and infinite at 0, and 0 × ∞ = NaN. The script reproduces it: gradients \[nan, nan, 0.25\] at x = (−1, 0, 4). The fix is the *double where*: feed the dangerous function a safe input, √(where(x > 0, x, 1)), and the result becomes \[0, 0, 0.25\].
- **Breaking the graph by accident.** Converting a tensor to a Python number or a NumPy array (`.item()`, `.numpy()`) or detaching it silently cuts the tape. Everything computed afterwards has no gradient.
- **Keeping the graph alive by accident.** Accumulating `total_loss += loss` instead of `loss.item()` keeps every step's entire graph in memory: a slow leak that ends in out-of-memory hours into a run.
- **In-place updates of saved values.** Overwriting a tensor that the backward pass will need corrupts the gradient. PyTorch detects this with version counters and raises an error, while JAX forbids in-place updates altogether.
- **Silent zero gradients.** argmax, rounding, integer casts and sorting indices have zero or undefined derivatives, so a loss built on them trains nothing. If a model does not learn, check that its gradients are non-zero and finite before tuning anything. `torch.autograd.set_detect_anomaly(True)` and JAX's `jax_debug_nans` flag locate the first operation that produced a NaN.

## Summary

- Automatic differentiation applies the chain rule to a program's elementary operations and returns derivatives exact up to rounding. Finite differences are approximate and need 2n evaluations. Symbolic differentiation suffers expression swell: 2,048 operations for the derivative of a 12-operation program.
- Forward mode carries a tangent beside every value (dual numbers, ε² = 0). One pass gives a Jacobian–vector product J**u**, so a full gradient needs n passes.
- Reverse mode records a tape, then sweeps it backwards accumulating adjoints. One sweep gives a vector–Jacobian product **w**ᵀJ, which for a scalar loss is the whole gradient. The sweep must run in reverse topological order, add contributions rather than assign them, and start from zeroed adjoints.
- By the cheap-gradient principle, a gradient costs a bounded multiple of the function, at most 5× in operation count, whatever n is. The scalar tapes here measured 28–40× in Python and 59–76× in Rust, flat in n, while forward mode grew in proportion to n.
- The price of reverse mode is memory proportional to the length of the computation. Checkpointing at spacing √L cut a measured peak from 67.3 to 21.9 MiB for 0.9 extra forward passes, and recursive schedules reach O(log L).
- Hessian–vector products come from forward-over-reverse at a small multiple of a gradient's cost, without forming the Hessian.
- Production systems are tapes over tensors (PyTorch), traced program transformations (JAX) or compiler transformations (Enzyme, Tapenade). Custom gradients need finite-difference tests, and branches need the double-where guard against NaNs.

## Cheat sheet

| Topic | Rule | Cost |
| --- | --- | --- |
| Dual numbers | (a + bε)(c + dε) = ac + (ad + bc)ε; g(a + bε) = g(a) + g′(a) bε | — |
| Forward mode (JVP) | v̇ᵢ = Σⱼ (∂φᵢ/∂vⱼ) v̇ⱼ in program order; seed **u**, get J**u** | One pass per direction; no storage |
| Reverse mode (VJP) | v̄ⱼ += v̄ᵢ (∂φᵢ/∂vⱼ) in reverse order; seed **w**, get **w**ᵀJ | One sweep per output combination; memory grows with the computation |
| Which mode | n inputs, m outputs: reverse when m ≪ n (training), forward when n ≪ m | — |
| Cheap gradient | cost(∇f) ≤ 5 × cost(f) in operations (Baur–Strassen) | Independent of n |
| Hessian–vector product | H**v** = ∇(∇f · **v**), forward-over-reverse | A few gradients; never forms H |
| Checkpointing | Every k-th activation stored; peak ≈ L/k + k, smallest at k = √L | At most one extra forward pass |
| PyTorch | `loss.backward()`, `torch.func.jvp`, `torch.func.vjp`, `torch.utils.checkpoint`, `torch.autograd.gradcheck` | — |
| JAX | `jax.grad`, `jax.jvp`, `jax.vjp`, `jax.hessian`, `jax.checkpoint`, `jax.custom_vjp` | — |

Debugging order when a model does not learn: are the gradients finite, are they non-zero, and do they match finite differences on a tiny input?

## Exercises

1. **L2.** For f(x, y) = x²y + eʸ at (1, 2), draw the computational graph, compute every value in a forward pass, and compute every adjoint by hand. Check your answer with the Python engine.
2. **L2.** A model has one million parameters. How many passes would forward mode need for one gradient, and how many would central differences need? Why does reverse mode need only one backward sweep?
3. **L3.** Add `relu` and a power with a constant exponent to the Python `Value` class. Check both against central differences, and explain what the check reports at x = 0 for `relu`.
4. **L3.** Remove the zeroing loop from `Value.backward` and call `backward` twice on the same output. What happens to the gradients? Why does PyTorch deliberately work this way?
5. **L4.** Compute Hessian–vector products for the 2-D Rosenbrock function at (1, 1) as central differences of reverse-mode gradients, H**v** ≈ (∇f(**x** + h**v**) − ∇f(**x** − h**v**))/2h, using the Rust crate. Compare them with the exact Hessian. Then sketch how to make `Var` generic over its value type to get exact forward-over-reverse products.
6. **L4.** Show that L/k + k is minimized at k = √L with value 2√L, and that the scheme recomputes L − L/k layers. Compare with the measured table for L = 64.
7. **L4.** In the Rust example, change the learning rate to 0.002 and run it. Explain what you see using the Hessian at the minimum.
8. **L5.** A model has 48 layers, each storing 2 GiB of activations at your batch size. After parameters, gradients and optimizer state, 40 GiB of accelerator memory remain. Which checkpoint spacings fit, which would you choose, and what does it cost?
9. **L5.** A colleague's loss contains `torch.where(d > 0, torch.sqrt(d), 0)`, where d is a squared distance. Gradients turn NaN for a few batches only. Explain why, and fix it.

**Answer sketches.** (1) The values are x² = 1, x²y = 2, eʸ = 7.389 and f = 9.389. The adjoints are ∂f/∂x = 2xy = 4 and ∂f/∂y = x² + eʸ = 8.389, where y receives two contributions, 1 and 7.389. (2) Forward mode needs 10⁶ passes and central differences 2 × 10⁶ evaluations. One reverse sweep gives **w**ᵀJ for **w** = 1, and the Jacobian of a scalar loss has a single row, the gradient. (3) A power with constant exponent p has local partial p·vᵖ⁻¹. The derivative of relu is 1 for v > 0 and 0 otherwise. At x = 0 the central difference gives 0.5, the average of the two one-sided slopes, while the engine reports the convention 0. A gradient check must avoid kinks. (4) The gradients double, because each sweep adds into the same adjoints. PyTorch keeps this so that gradients from several micro-batches can be summed before one optimizer step (gradient accumulation), which is why `zero_grad` exists. (5) The exact Hessian at (1, 1) is \[\[802, −400\], \[−400, 200\]\], and with h = 10⁻⁵ the difference quotients match it to about 10⁻¹⁰ relative error (10⁻⁶ with h = 10⁻³, where truncation dominates). For exact products, make `Var` generic over a value type that is itself a `Scalar` (for example `Dual`). Then the local partials carry tangents, and the adjoints of a sweep seeded with **v** in the tangents are H**v**. (6) Setting the derivative −L/k² + 1 to zero gives k = √L. The forward pass evaluates L layers, and recomputation adds k − 1 per segment for L/k segments, that is L − L/k. For L = 64 and k = 8 that is 16 stored activations and 56 extra layers, exactly as measured. (7) The largest Hessian eigenvalue at the minimum is about 1001.6, so a step must stay below 2/1001.6 ≈ 0.001997 (chapter [1.4](04-calculus.md)). At 0.002 the iterate reaches f = 1.8 × 10⁻⁸ by step 10,000. It is then pushed out along the stiff direction and settles into an oscillation with f = 1.25 × 10⁻³, from step 30,000 on. (8) Storing everything needs 96 GiB, so the condition is 48/k + k ≤ 20 activations (40 GiB / 2 GiB). Spacings 3, 4, 6, 8, 12 and 16 fit (k = 3 gives 19 activations, 38 GiB). Choose the smallest that fits, k = 3, because it recomputes least: 48 − 16 = 32 layers, two-thirds of a forward pass. That raises a step from about 3 to about 3.67 forward-pass equivalents, roughly 22% more time. (9) When two points coincide, d = 0 exactly. The backward pass of `where` sends 0 to the square root, whose local derivative 1/(2√d) is infinite there, and 0 × ∞ = NaN. Fix it with the double where, `torch.where(d > 0, torch.sqrt(torch.where(d > 0, d, 1.0)), 0.0)`, or compute the distance with a smooth floor if the model allows it.

## Interview questions

**L2. What is the difference between automatic, symbolic and numerical differentiation?** Numerical differentiation approximates derivatives from function values (finite differences): it is simple but inexact and needs about 2n evaluations for n inputs. Symbolic differentiation manipulates formulas: it is exact, but needs a closed form and can blow up in size. Automatic differentiation applies the chain rule to the operations a program actually executes. It is exact up to rounding, handles loops and branches, and in reverse mode costs a small multiple of one evaluation.

**L3. Why are neural networks trained with reverse mode, and when would you use forward mode?** A loss has millions or billions of inputs and one output. Reverse mode gives the whole gradient in one backward sweep, while forward mode would need one pass per parameter. Forward mode wins for few inputs and many outputs, such as sensitivities of a simulation to one parameter, and as the inner step of Hessian–vector products, where it needs no stored tape.

**L3. Why are adjoints accumulated with += and why must gradients be zeroed?** A value used in several places receives one contribution per use, and the total derivative is their sum. Because of the accumulation, a second backward pass adds to the first unless the gradients are reset. Frameworks exploit this for gradient accumulation across micro-batches.

**L4. State the cheap-gradient principle. What is its price?** The gradient of a scalar function costs a bounded multiple of the function itself, independent of the number of inputs: at most five times the operation count by Baur and Strassen, and about three forward passes in total for dense networks. The price is memory: every intermediate value that a local derivative needs must be kept, or recomputed, until the backward sweep reaches it.

**L4. How do you compute a Hessian–vector product without forming the Hessian?** As the directional derivative of the gradient, H**v** = ∇(∇f · **v**). Run reverse mode on dual numbers seeded with **v** (forward-over-reverse), or call `jax.jvp` on `jax.grad`. It costs a few gradient evaluations whatever the dimension, which makes Newton-CG and power iteration for the top curvature feasible.

**L5. A model runs inference on one accelerator but runs out of memory in training. Why, and what are your options?** Training must also hold gradients, optimizer state and, above all, the activations stored for the backward pass. Those scale with batch size and sequence length. Options, roughly in order of effort: gradient checkpointing (selective if possible), a smaller micro-batch with gradient accumulation, 16-bit activations (chapter [1.12](12-numerical-computing.md)), fused kernels such as FlashAttention, and sharding parameters, optimizer state and activations across devices.

**L5. Compare PyTorch's and JAX's approaches to autodiff.** PyTorch records a tape while ordinary Python runs (define-by-run). Any control flow works and debugging is direct, but whole-program optimization needs a separate compiler (`torch.compile`). JAX traces functions and treats `grad`, `jvp`, `vjp` and `vmap` as composable program transformations compiled by XLA. That makes higher-order derivatives and batching trivial and enables fusion, at the cost of structured control flow, pure functions and recompilation when shapes change.

**L5. When would you write a custom backward pass, and how do you make sure it is right?** For numerical stability (fused softmax cross-entropy), for memory or speed (a fused kernel that recomputes instead of storing), for a deliberate surrogate (the straight-through estimator) or to stop gradients. Verify it with a finite-difference check in float64 on small random inputs away from kinks, and keep that test in the suite, because the framework will trust the rule blindly.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2–L3 | Andrej Karpathy, [micrograd](https://github.com/karpathy/micrograd) | A scalar reverse-mode engine of about 100 lines with a small neural-network library; a good companion to this chapter's `Value` class |
| L3 | Atilim Gunes Baydin, Barak Pearlmutter, Alexey Radul and Jeffrey Siskind, [Automatic Differentiation in Machine Learning: a Survey](https://arxiv.org/abs/1502.05767) (JMLR, 2018) | The standard overview of modes, implementations and history; its tables trace the same running example used here |
| L3–L4 | JAX documentation, [The Autodiff Cookbook](https://docs.jax.dev/en/latest/notebooks/autodiff_cookbook.html) | jvp, vjp and Hessian–vector products in a production system, with runnable examples |
| L4 | Andreas Griewank and Andrea Walther, *Evaluating Derivatives: Principles and Techniques of Algorithmic Differentiation*, 2nd edition (SIAM, 2008) | The reference text: complexity bounds, checkpointing schedules, higher derivatives, sparsity |
| L4 | Barak A. Pearlmutter, “Fast Exact Multiplication by the Hessian”, *Neural Computation* 6(1), 1994 | The origin of Hessian–vector products by forward-over-reverse |
| L5 | Tianqi Chen, Bing Xu, Chiyuan Zhang and Carlos Guestrin, [Training Deep Nets with Sublinear Memory Cost](https://arxiv.org/abs/1604.06174) (2016) | √n checkpointing in practice: a 1,000-layer network from 48 GB to 7 GB for about 30% more time |
| L5 | Vijay Korthikanti and colleagues, [Reducing Activation Recomputation in Large Transformer Models](https://arxiv.org/abs/2205.05198) (2022) | Selective recomputation and sequence parallelism for large transformers |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.5 Matrix calculus](05-matrix-calculus.md) · [1.7 Probability →](07-probability.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
