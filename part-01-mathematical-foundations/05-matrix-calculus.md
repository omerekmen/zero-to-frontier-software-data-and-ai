# 1.5 Matrix calculus

[Contents](../README.md) · [Part I](README.md) · [← 1.4 Calculus](04-calculus.md) · [1.6 Automatic differentiation →](06-automatic-differentiation.md) · [Code](code/)

Real models are written in vectors and matrices, so their gradients are too. Matrix calculus is the bookkeeping that lets you differentiate expressions like ‖*XW* − *Y*‖² or softmax(*QK*ᵀ/√*d*)*V* in one line instead of entry by entry. This chapter fixes the conventions, teaches the differential method that derives almost every identity in a few steps, and works through the derivations that ML code relies on: least squares, softmax with cross-entropy, linear layers and attention. Every identity is checked numerically, and a Rust linear layer with a hand-written backward pass trains a classifier.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | Big idea through Python | Differentiate scalar functions of vectors and matrices with the differential method; derive the gradients of least squares, softmax cross-entropy, linear layers and attention; check them numerically |
| L4 | + Theory, Rust | Reason with Fréchet derivatives, vectorization and Kronecker products; derive Hessians and use implicit differentiation; implement and verify a backward pass |
| L5 | + Architecture and trade-offs | Estimate the compute and memory of backward passes, choose between vector–Jacobian and Jacobian–vector products, and understand why fused kernels recompute rather than store |

Prerequisites: chapters [1.2](02-vectors-and-matrices.md) and [1.4](04-calculus.md). Chapter [1.6](06-automatic-differentiation.md) automates everything here.

## [L3] The big idea: derivatives that respect shapes

Chapter [1.4](04-calculus.md) differentiated functions of numbers. A neural-network layer is a function of matrices: it takes a batch *X* of shape n×d, multiplies by a weight matrix *W* of shape d×k, adds a bias, and passes the result on. Training needs ∂*L*/∂*W*, the derivative of a single number (the loss) with respect to every one of the d·k weights, arranged so that the update *W* ← *W* − η ∂*L*/∂*W* makes sense. That arrangement is the first idea of matrix calculus: the gradient of a scalar with respect to a matrix is a matrix of the same shape.

The second idea is that the chain rule still works, as long as the shapes line up. Given the gradient arriving from above, ∂*L*/∂*Z*, the gradients of the layer's inputs are matrix products, and there is usually only one way to multiply the available matrices that produces the right shape:

![Each gradient has the same shape as its variable, which pins down the formula. A linear layer Z = XW + b · forward in grey, backward in blue](images/05-1-each-gradient-has-the-same-shape.png)

*A linear layer Z = XW + b · forward in grey, backward in blue*

This “shape-matching” check catches most mistakes before any algebra, and the method in this chapter supplies the algebra when you need a proof. The third idea is economy: we never form the full table of derivatives of every output with respect to every input (for this layer that table would have n·k × d·k entries). We only ever need products of that table with a vector, which is what makes backpropagation affordable.

## [L3] Conventions: gradients, Jacobians, matrix gradients, layouts

Matrix-calculus sources disagree about where to put transposes, and most confusion comes from mixing their conventions. This series fixes one set and states it once.

| Function | Derivative | Shape | Defined by |
| --- | --- | --- | --- |
| *f*: ℝⁿ → ℝ | gradient ∇*f*(**x**) | n, a column like **x** | (∇*f*)ᵢ = ∂*f*/∂xᵢ |
| **f**: ℝⁿ → ℝᵐ | Jacobian *J* | m × n | *J*ᵢⱼ = ∂fᵢ/∂xⱼ |
| *f*: ℝ^(m×n) → ℝ | gradient ∇\_*X* *f* | m × n, the shape of *X* | (∇\_*X* *f*)ᵢⱼ = ∂*f*/∂*X*ᵢⱼ |
| *f*: ℝⁿ → ℝ | Hessian *H* | n × n, symmetric | *H*ᵢⱼ = ∂²*f*/∂xᵢ∂xⱼ |

Two rules make this consistent:

- **Gradients have the shape of the variable.** That is what every framework stores in `.grad`, and it is what makes the update **w** ← **w** − η∇*L* type-check.
- **Jacobians are “output index first”** (*numerator layout*), so that the best linear approximation reads **f**(**x** + d**x**) ≈ **f**(**x**) + *J* d**x**, exactly like the one-variable *f*(*x* + *h*) ≈ *f*(*x*) + *f*′(*x*)*h*. For a scalar function the Jacobian is a 1 × n row, and the gradient is its transpose.

Some books use the opposite (*denominator*) layout for Jacobians, which transposes every chain-rule product. When copying a formula from a paper or a reference table, check which layout it uses by testing one entry or one shape.

### The inner product that ties it together

For matrices of the same shape, the *Frobenius inner product* is

```math
\langle A, B \rangle = \mathop{\mathrm{tr}}(A^\top B) = \sum_{i,j} A_{ij} B_{ij}
```

and the change in a scalar function is always the inner product of its gradient with the change in the input:

```math
df = \langle \nabla_X f,\ dX \rangle = \mathop{\mathrm{tr}}\big( (\nabla_X f)^\top dX \big)
```

That single line is the definition used in the next section: compute d*f*, rewrite it as tr(*G*ᵀ d*X*), and read off ∇\_*X* *f* = *G*.

### Products with Jacobians

Backpropagation never builds a Jacobian. It computes *vector–Jacobian products* (VJPs) **v**ᵀ*J*: given how the loss changes with a layer's output, how does it change with the layer's input? Forward-mode automatic differentiation computes *Jacobian–vector products* (JVPs) *J***u**: if the input moves in direction **u**, how does the output move? Chapter [1.6](06-automatic-differentiation.md) builds both; this chapter derives the formulas they apply.

## [L3] The differential method and its rules

Differentiating entry by entry works but is slow and error-prone. The *differential method* treats d*X* as a small matrix of changes and manipulates it with ordinary algebra, then reads the gradient off the result. Three steps:

1. Write the function with traces where convenient (a scalar equals its own trace).
2. Take the differential using the rules below, keeping the order of matrix factors.
3. Use the cyclic property of the trace to bring the result to the form d*f* = tr(*G*ᵀ d*X*). Then ∇\_*X* *f* = *G*.

### The rules

| Expression | Differential |
| --- | --- |
| A constant *A* | 0 |
| *αX* + *βY* | *α* d*X* + *β* d*Y* |
| *XY* | (d*X*)*Y* + *X*(d*Y*), order kept |
| *X*ᵀ | (d*X*)ᵀ |
| tr *X* | tr(d*X*) |
| *X*⁻¹ | −*X*⁻¹(d*X*)*X*⁻¹ |
| log det *X* | tr(*X*⁻¹ d*X*) |
| *f*(*X*) applied entrywise | *f*′(*X*) ⊙ d*X* (⊙ is the entrywise product) |

The inverse rule follows from differentiating *XX*⁻¹ = *I*: (d*X*)*X*⁻¹ + *X* d(*X*⁻¹) = 0. The log-determinant rule is proved in the L4 layer.

### The trace identities that finish the job

- **Cyclic:** tr(*ABC*) = tr(*BCA*) = tr(*CAB*), for compatible shapes.
- **Transpose:** tr(*A*ᵀ) = tr(*A*).
- **Entrywise products:** tr(*A*ᵀ(*B* ⊙ *C*)) = tr((*A* ⊙ *B*)ᵀ *C*).

### Three examples

**A quadratic form.** For *f*(**x**) = **x**ᵀ*A***x**:

```math
df = d\mathbf{x}^\top A \mathbf{x} + \mathbf{x}^\top A\, d\mathbf{x} = \mathbf{x}^\top A^\top d\mathbf{x} + \mathbf{x}^\top A\, d\mathbf{x} = \big((A + A^\top)\mathbf{x}\big)^{\!\top} d\mathbf{x} \ \Rightarrow\ \nabla f = (A + A^\top)\mathbf{x}
```

(the first term is a scalar, so it equals its transpose). For symmetric *A* this is 2*A***x**, the matrix version of (*ax*²)′ = 2*ax*.

**Least squares with a weight matrix.** For *f*(*W*) = ‖*XW* − *Y*‖\_F² = tr(*R*ᵀ*R*) with residual *R* = *XW* − *Y*, d*R* = *X* d*W*, so

```math
df = \mathop{\mathrm{tr}}(dR^\top R) + \mathop{\mathrm{tr}}(R^\top dR) = 2\mathop{\mathrm{tr}}(R^\top X\, dW) = 2\mathop{\mathrm{tr}}\big( (X^\top R)^\top dW \big) \ \Rightarrow\ \nabla_W f = 2X^\top (XW - Y)
```

**The log-determinant.** For *f*(*X*) = log det *X*, d*f* = tr(*X*⁻¹ d*X*) = tr((*X*⁻ᵀ)ᵀ d*X*), so ∇*f* = *X*⁻ᵀ, which is *X*⁻¹ for symmetric *X*. This identity is how the maximum-likelihood covariance of a Gaussian is derived (L4 layer).

## [L3] The identity table

The identities below cover nearly every gradient in classical ML. Each was checked against central differences on random matrices in the Python layer; the last column is the relative error of that check, at the level expected from rounding.

| Function | Gradient | Numerical check |
| --- | --- | --- |
| **a**ᵀ**x** | **a** | 4.0 × 10⁻¹¹ |
| **x**ᵀ*A***x** | (*A* + *A*ᵀ)**x** | 4.9 × 10⁻¹¹ |
| ‖**x**‖² | 2**x** | 2.5 × 10⁻¹¹ |
| ‖*M***x** − **b**‖² | 2*M*ᵀ(*M***x** − **b**) | 2.2 × 10⁻¹⁰ |
| tr(*BX*) | *B*ᵀ | 5.7 × 10⁻¹¹ |
| tr(*X*ᵀ*AX*) | (*A* + *A*ᵀ)*X* | 1.9 × 10⁻¹⁰ |
| ‖*X*‖\_F² | 2*X* | 2.0 × 10⁻¹⁰ |
| log det *X* | *X*⁻ᵀ | 1.6 × 10⁻⁹ |
| tr(*BX*⁻¹) | −*X*⁻ᵀ*B*ᵀ*X*⁻ᵀ | 5.0 × 10⁻¹⁰ |
| ‖*DW* − *Y*‖\_F² | 2*D*ᵀ(*DW* − *Y*) | 1.0 × 10⁻¹⁰ |
| softmax(**z**) (vector output) | Jacobian diag(**p**) − **pp**ᵀ | 1.2 × 10⁻¹⁰ |
| −log softmax(**z**)ᵧ | **p** − **e**ᵧ | 1.2 × 10⁻¹⁰ |

Two habits keep the table honest when you extend it. First, check shapes: ∇ tr(*BX*) must have the shape of *X*, and *B*ᵀ does whenever *BX* is square. Second, check a symmetric special case against one-variable calculus: with 1×1 matrices, tr(*X*ᵀ*AX*) = *ax*² and its gradient 2*ax* matches (*A* + *A*ᵀ)*X*.

## [L3] Derivations ML uses

### Least squares and ridge regression

For *L*(**w**) = ‖*X***w** − **y**‖² the table gives ∇*L* = 2*X*ᵀ(*X***w** − **y**). Setting it to zero gives the *normal equations* *X*ᵀ*X***w** = *X*ᵀ**y** of chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md). Adding a ridge penalty λ‖**w**‖² adds 2λ**w** to the gradient, so the minimizer solves (*X*ᵀ*X* + λ*I*)**w** = *X*ᵀ**y**. Differentiating once more, the Hessian is 2*X*ᵀ*X* (plus 2λ*I*), positive semidefinite (definite with ridge), so the loss is convex and the stationary point is the global minimum. In the Python layer the gradient at the closed-form solutions is 3.5 × 10⁻¹⁵ and 2.9 × 10⁻¹⁵, zero to rounding.

### Softmax and cross-entropy

The softmax turns K scores into probabilities, *p*ᵢ = e^(*z*ᵢ) / Σₖ e^(*z*ₖ). Differentiating the quotient,

```math
\frac{\partial p_i}{\partial z_j} = p_i\,(\delta_{ij} - p_j) \qquad\Longleftrightarrow\qquad J = \mathop{\mathrm{diag}}(\mathbf{p}) - \mathbf{p}\mathbf{p}^\top
```

where δᵢⱼ is 1 if i = j and 0 otherwise. *J* is symmetric and positive semidefinite, and its rows sum to zero: adding the same constant to every score changes nothing, which is also why softmax code subtracts the maximum score first. For **z** = (2, 1, 0.1), **p** = (0.659, 0.2424, 0.0986) and the first row of *J* is (0.2247, −0.1598, −0.065).

The cross-entropy loss for true class y simplifies before any differentiation:

```math
-\log p_y = -z_y + \log \sum_{k} e^{z_k} \qquad\Rightarrow\qquad \nabla_{\mathbf{z}} (-\log p_y) = \mathbf{p} - \mathbf{e}_y
```

because the gradient of log Σ e^(*z*ₖ) (the *log-sum-exp*) is the softmax itself. For the example with y = first class, the gradient is (−0.341, 0.2424, 0.0986): push the true score up, push the others down in proportion to their probability. For a batch of n examples with mean loss, stack the rows: ∂*L*/∂*Z* = (*P* − *Y*)/n, with *Y* the one-hot label matrix. This is the multi-class version of chapter [1.4](04-calculus.md)'s σ(*z*) − *y*.

### A linear layer

For *Z* = *XW* + **1b**ᵀ (the bias added to every row) and an upstream gradient *G* = ∂*L*/∂*Z*, the change in the loss is d*L* = tr(*G*ᵀ d*Z*), and

```math
dZ = dX\,W + X\,dW + \mathbf{1}\,d\mathbf{b}^\top
```

Substituting and using the cyclic trace property on each term:

```math
dL = \mathop{\mathrm{tr}}\big((GW^\top)^\top dX\big) + \mathop{\mathrm{tr}}\big((X^\top G)^\top dW\big) + (G^\top \mathbf{1})^\top d\mathbf{b}
```

so ∂*L*/∂*X* = *GW*ᵀ, ∂*L*/∂*W* = *X*ᵀ*G* and ∂*L*/∂**b** = *G*ᵀ**1**, the column sums of *G*: exactly the shapes in the drawing above. Note the cost: the backward pass needs two matrix products of the same size as the forward one, so it takes about twice as long; the Python layer measures a ratio of 1.7 to 2.1.

### Scaled dot-product attention

The core of a transformer (Part XVI) computes, for queries *Q*, keys *K* and values *V* (each T × d),

```math
S = \frac{QK^\top}{\sqrt{d}}, \qquad P = \mathop{\mathrm{softmax}}_{\text{rows}}(S), \qquad O = PV
```

Given *G* = ∂*L*/∂*O*, backpropagate through the three steps in reverse, applying the linear-layer result to each product and the softmax Jacobian to each row:

| Step | Gradient |
| --- | --- |
| *O* = *PV* | ∂*L*/∂*V* = *P*ᵀ*G*, and ∂*L*/∂*P* = *GV*ᵀ |
| *P* = softmax(*S*) row by row | ∂*L*/∂*S* = *P* ⊙ (∂*L*/∂*P* − **r1**ᵀ), where rᵢ = Σⱼ (∂*L*/∂*P* ⊙ *P*)ᵢⱼ |
| *S* = *QK*ᵀ/√*d* | ∂*L*/∂*Q* = (∂*L*/∂*S*)*K*/√*d*, and ∂*L*/∂*K* = (∂*L*/∂*S*)ᵀ*Q*/√*d* |

The softmax row follows from applying diag(**p**) − **pp**ᵀ to each row's upstream gradient **g**: (diag(**p**) − **pp**ᵀ)**g** = **p** ⊙ (**g** − (**p**ᵀ**g**)**1**), which never forms the T×T Jacobian of each row. A NumPy implementation of these formulas matches central differences to 2.3 × 10⁻¹⁰ for *Q*, 8.2 × 10⁻¹⁰ for *K* and 9.4 × 10⁻¹¹ for *V*.

## [L3] Python: every identity checked numerically

The script needs only NumPy (tested with Python 3.15.2 and NumPy 2.5.5). Its core is a 15-line `num_grad` that perturbs each entry of an array of any shape; everything else compares a formula from this chapter with it. Writing such a checker once and reusing it is the habit that makes custom gradients safe.

```python
"""Chapter 1.5 Matrix calculus: every identity in the chapter, checked numerically.

Run:  python3 ch1_5_matrix_calculus.py
Tested with Python 3.15.2 and NumPy 2.5.5.
"""
import time

import numpy as np

rng = np.random.default_rng(0)


def num_grad(f, X, h=1e-6):
    """Central-difference gradient of a scalar function f at an array X of any shape."""
    G = np.zeros_like(X)
    it = np.nditer(X, flags=["multi_index"])
    for _ in it:
        i = it.multi_index
        old = X[i]
        X[i] = old + h
        up = f(X)
        X[i] = old - h
        down = f(X)
        X[i] = old
        G[i] = (up - down) / (2 * h)
    return G


def rel_err(a, b):
    return np.linalg.norm(a - b) / max(np.linalg.norm(a) + np.linalg.norm(b), 1e-300)


n, d, k = 6, 4, 3
a, x, b = rng.normal(size=d), rng.normal(size=d), rng.normal(size=n)
A, M = rng.normal(size=(d, d)), rng.normal(size=(n, d))
Xm, Bm = rng.normal(size=(d, d)), rng.normal(size=(d, d))
S = rng.normal(size=(d, d))
S = S @ S.T + d * np.eye(d)                       # symmetric positive definite
Wm, Ym, Dm = rng.normal(size=(d, k)), rng.normal(size=(n, k)), rng.normal(size=(n, d))

# --- 1. The identity table ------------------------------------------------------
checks = [
    ("grad a^T x = a", lambda v: a @ v, x, a),
    ("grad x^T A x = (A + A^T) x", lambda v: v @ A @ v, x, (A + A.T) @ x),
    ("grad ||x||^2 = 2x", lambda v: v @ v, x, 2 * x),
    ("grad ||Mx - b||^2 = 2 M^T (Mx - b)", lambda v: np.sum((M @ v - b) ** 2), x, 2 * M.T @ (M @ x - b)),
    ("grad_X tr(BX) = B^T", lambda X: np.trace(Bm @ X), Xm, Bm.T),
    ("grad_X tr(X^T A X) = (A + A^T) X", lambda X: np.trace(X.T @ A @ X), Xm, (A + A.T) @ Xm),
    ("grad_X ||X||_F^2 = 2X", lambda X: np.sum(X**2), Xm, 2 * Xm),
    ("grad_X log det X = X^-T (X SPD)", lambda X: np.linalg.slogdet(X)[1], S.copy(), np.linalg.inv(S).T),
    ("grad_X tr(B X^-1) = -X^-T B^T X^-T", lambda X: np.trace(Bm @ np.linalg.inv(X)), S.copy(),
     -np.linalg.inv(S).T @ Bm.T @ np.linalg.inv(S).T),
    ("grad_W ||D W - Y||_F^2 = 2 D^T (D W - Y)", lambda W: np.sum((Dm @ W - Ym) ** 2), Wm.copy(),
     2 * Dm.T @ (Dm @ Wm - Ym)),
]
print("identity                                     relative error vs central differences")
for name, f, X0, G in checks:
    print(f"  {name:<42} {rel_err(num_grad(f, X0.copy()), G):.1e}")

# --- 2. Least squares and ridge: the gradient vanishes at the closed form ---------
lam = 0.5
w_ls = np.linalg.solve(Dm.T @ Dm, Dm.T @ Ym[:, 0])
w_ridge = np.linalg.solve(Dm.T @ Dm + lam * np.eye(d), Dm.T @ Ym[:, 0])
g_ls = 2 * Dm.T @ (Dm @ w_ls - Ym[:, 0])
g_ridge = 2 * Dm.T @ (Dm @ w_ridge - Ym[:, 0]) + 2 * lam * w_ridge
print(f"\nleast squares gradient at solution: {np.linalg.norm(g_ls):.1e}; ridge: {np.linalg.norm(g_ridge):.1e}")

# --- 3. Softmax Jacobian and the cross-entropy gradient ----------------------------


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


z = np.array([2.0, 1.0, 0.1])
p = softmax(z)
J = np.diag(p) - np.outer(p, p)
J_num = np.column_stack([num_grad(lambda v, i=i: softmax(v)[i], z.copy()) for i in range(3)]).T
print(f"\nsoftmax({z}) = {np.round(p, 4)}")
print("Jacobian diag(p) - p p^T =\n", np.round(J, 4), f"\nrelative error vs numeric {rel_err(J, J_num):.1e}")
y_cls = 0
ce_grad = p - np.eye(3)[y_cls]
print(f"cross-entropy gradient p - onehot(y) = {np.round(ce_grad, 4)}, "
      f"error {rel_err(ce_grad, num_grad(lambda v: -np.log(softmax(v)[y_cls]), z.copy())):.1e}")

# --- 4. A linear layer: forward and backward ------------------------------------------
X = rng.normal(size=(n, d))
W = rng.normal(size=(d, k))
bias = rng.normal(size=k)
G_out = rng.normal(size=(n, k))                       # upstream gradient dL/dY for L = sum(Y * G_out)
loss_lin = lambda W_, X_, b_: np.sum((X_ @ W_ + b_) * G_out)  # noqa: E731
dW, dX, db = X.T @ G_out, G_out @ W.T, G_out.sum(axis=0)
print("\nlinear layer Y = XW + b, upstream gradient G:")
print(f"  dW = X^T G   error {rel_err(dW, num_grad(lambda W_: loss_lin(W_, X, bias), W.copy())):.1e}")
print(f"  dX = G W^T   error {rel_err(dX, num_grad(lambda X_: loss_lin(W, X_, bias), X.copy())):.1e}")
print(f"  db = sum(G)  error {rel_err(db, num_grad(lambda b_: loss_lin(W, X, b_), bias.copy())):.1e}")

# --- 5. Scaled dot-product attention: forward and backward ---------------------------
T, dk = 5, 4
Q, K, V = rng.normal(size=(T, dk)), rng.normal(size=(T, dk)), rng.normal(size=(T, dk))
G_att = rng.normal(size=(T, dk))


def attention(Q_, K_, V_):
    Sc = Q_ @ K_.T / np.sqrt(dk)
    Sc = Sc - Sc.max(axis=1, keepdims=True)
    P_ = np.exp(Sc)
    P_ /= P_.sum(axis=1, keepdims=True)
    return P_ @ V_, P_


def attention_backward(Q_, K_, V_, dO):
    O_, P_ = attention(Q_, K_, V_)
    dV = P_.T @ dO
    dP = dO @ V_.T
    dS = P_ * (dP - np.sum(dP * P_, axis=1, keepdims=True))   # row-wise softmax backward
    dQ = dS @ K_ / np.sqrt(dk)
    dK = dS.T @ Q_ / np.sqrt(dk)
    return dQ, dK, dV


dQ, dK, dV = attention_backward(Q, K, V, G_att)
L_att = lambda Q_, K_, V_: np.sum(attention(Q_, K_, V_)[0] * G_att)  # noqa: E731
print("\nattention O = softmax(Q K^T / sqrt(d)) V:")
print(f"  dQ error {rel_err(dQ, num_grad(lambda Z: L_att(Z, K, V), Q.copy())):.1e}")
print(f"  dK error {rel_err(dK, num_grad(lambda Z: L_att(Q, Z, V), K.copy())):.1e}")
print(f"  dV error {rel_err(dV, num_grad(lambda Z: L_att(Q, K, Z), V.copy())):.1e}")

# --- 6. Gaussian maximum likelihood: the gradient in Sigma vanishes at the sample covariance
data = rng.multivariate_normal(np.zeros(3), [[2.0, 0.5, 0.0], [0.5, 1.0, 0.3], [0.0, 0.3, 1.5]], size=500)
mu = data.mean(axis=0)
C = (data - mu).T @ (data - mu) / len(data)


def neg_loglik(Sig):
    Sig = (Sig + Sig.T) / 2
    inv = np.linalg.inv(Sig)
    r = data - mu
    return 0.5 * len(data) * np.linalg.slogdet(Sig)[1] + 0.5 * np.einsum("ij,jk,ik->", r, inv, r)


g_mle = num_grad(neg_loglik, C.copy())
g_off = num_grad(neg_loglik, 1.1 * C)
print(f"\nGaussian MLE: |gradient of -log-likelihood| at the sample covariance = {np.linalg.norm(g_mle):.1e}; "
      f"at 1.1 x sample covariance = {np.linalg.norm(g_off):.1f}")

# --- 7. Implicit differentiation: x(t) solves (A + t I) x = c ------------------------
Asym = A @ A.T + np.eye(d)
c = rng.normal(size=d)
t0 = 0.3
x_of = lambda t: np.linalg.solve(Asym + t * np.eye(d), c)  # noqa: E731
dx_implicit = -np.linalg.solve(Asym + t0 * np.eye(d), x_of(t0))
dx_numeric = (x_of(t0 + 1e-6) - x_of(t0 - 1e-6)) / 2e-6
print(f"implicit derivative dx/dt = -(A + tI)^-1 x: error vs numeric {rel_err(dx_implicit, dx_numeric):.1e}")

# --- 8. What a backward pass costs: forward vs backward of a large linear layer ------
nb, din, dout = 4096, 1024, 1024
Xb = rng.normal(size=(nb, din)).astype(np.float32)
Wb = rng.normal(size=(din, dout)).astype(np.float32)
Gb = rng.normal(size=(nb, dout)).astype(np.float32)


def best(f, reps=5):
    t = []
    for _ in range(reps):
        s = time.perf_counter()
        f()
        t.append(time.perf_counter() - s)
    return min(t)


t_fwd = best(lambda: Xb @ Wb)
t_bwd = best(lambda: (Xb.T @ Gb, Gb @ Wb.T))
print(f"\nlinear layer {nb}x{din} @ {din}x{dout} in float32: forward {t_fwd * 1e3:.1f} ms, "
      f"backward (dW and dX) {t_bwd * 1e3:.1f} ms, ratio {t_bwd / t_fwd:.2f}")
```

Output:

```text
identity                                     relative error vs central differences
  grad a^T x = a                             4.0e-11
  grad x^T A x = (A + A^T) x                 4.9e-11
  grad ||x||^2 = 2x                          2.5e-11
  grad ||Mx - b||^2 = 2 M^T (Mx - b)         2.2e-10
  grad_X tr(BX) = B^T                        5.7e-11
  grad_X tr(X^T A X) = (A + A^T) X           1.9e-10
  grad_X ||X||_F^2 = 2X                      2.0e-10
  grad_X log det X = X^-T (X SPD)            1.6e-09
  grad_X tr(B X^-1) = -X^-T B^T X^-T         5.0e-10
  grad_W ||D W - Y||_F^2 = 2 D^T (D W - Y)   1.0e-10

least squares gradient at solution: 3.5e-15; ridge: 2.9e-15

softmax([2.  1.  0.1]) = [0.659  0.2424 0.0986]
Jacobian diag(p) - p p^T =
 [[ 0.2247 -0.1598 -0.065 ]
 [-0.1598  0.1837 -0.0239]
 [-0.065  -0.0239  0.0889]] 
relative error vs numeric 1.2e-10
cross-entropy gradient p - onehot(y) = [-0.341   0.2424  0.0986], error 1.2e-10

linear layer Y = XW + b, upstream gradient G:
  dW = X^T G   error 6.7e-11
  dX = G W^T   error 9.8e-11
  db = sum(G)  error 3.2e-10

attention O = softmax(Q K^T / sqrt(d)) V:
  dQ error 2.3e-10
  dK error 8.2e-10
  dV error 9.4e-11

Gaussian MLE: |gradient of -log-likelihood| at the sample covariance = 4.1e-06; at 1.1 x sample covariance = 36.3
implicit derivative dx/dt = -(A + tI)^-1 x: error vs numeric 2.4e-11

linear layer 4096x1024 @ 1024x1024 in float32: forward 46.3 ms, backward (dW and dX) 93.5 ms, ratio 2.02
```

**Reading it.** Every formula agrees with central differences to between 10⁻¹¹ and 10⁻⁹, the accuracy expected from a step of 10⁻⁶ (chapter [1.4](04-calculus.md)). The Gaussian line shows the maximum-likelihood result of the L4 layer: the gradient is 4.1 × 10⁻⁶ at the sample covariance, finite-difference noise, against 36.3 at a covariance just 10% too large. The timing line confirms that a backward pass through a linear layer costs about two forward passes; across runs the ratio was 1.8 to 2.1.

## [L4] Theory: Fréchet derivatives, vec and Kronecker, Hessians, implicit differentiation

### The derivative is a linear map

The clean way to think about every case at once: a function *f* between spaces of vectors or matrices is *differentiable* at *X* if there is a linear map D*f*(*X*) with

```math
f(X + H) = f(X) + Df(X)[H] + o(\|H\|)
```

This is the *Fréchet derivative*. The Jacobian is just its matrix in coordinates, and for a scalar *f* the gradient is the matrix that represents D*f*(*X*) through the inner product, D*f*(*X*)\[*H*\] = ⟨∇*f*(*X*), *H*⟩. The chain rule becomes a statement about composing linear maps:

```math
D(g \circ f)(X) = Dg\big(f(X)\big) \circ Df(X)
```

and backpropagation is the same composition read through *adjoints* (transposes): if **v** is the gradient with respect to *g*'s output, the gradient with respect to *f*'s input is D*f*(*X*)ᵀ\[D*g*(*f*(*X*))ᵀ\[**v**\]\]. Every row of the derivation table for attention is the adjoint of one linear map applied to an upstream gradient.

### Vectorization and Kronecker products

To write a matrix-to-matrix derivative as an ordinary Jacobian, stack columns into a vector with vec(·). The key identity is

```math
\mathop{\mathrm{vec}}(AXB) = (B^\top \otimes A)\, \mathop{\mathrm{vec}}(X)
```

where ⊗ is the Kronecker product. For a linear layer *Z* = *XW*, vec(*Z*) = (*I*ₖ ⊗ *X*) vec(*W*), so the Jacobian of *Z* with respect to *W* is *I*ₖ ⊗ *X*, an nk × dk matrix. For the layer timed in the Python layer (n = 4,096, d = k = 1,024) it would have about 4.4 × 10¹² entries, roughly 35 TB in float64, while the vector–Jacobian product it represents, *X*ᵀ*G*, has about a million. That gap is why no practical system ever forms a Jacobian, and why the identity is a tool for proofs rather than for code.

### The log-determinant, proved

For invertible *X* and small *H*, det(*X* + *H*) = det *X* · det(*I* + *X*⁻¹*H*), and det(*I* + *E*) = 1 + tr *E* + O(‖*E*‖²) (expand along the diagonal). Taking logs, log det(*X* + *H*) = log det *X* + tr(*X*⁻¹*H*) + O(‖*H*‖²), so D(log det)(*X*)\[*H*\] = tr(*X*⁻¹*H*) and the gradient is *X*⁻ᵀ.

### Hessians of matrix expressions

The second derivative is the derivative of the gradient map. Three Hessians recur:

| Loss | Hessian | Consequence |
| --- | --- | --- |
| Least squares ‖*X***w** − **y**‖² | 2*X*ᵀ*X* | Constant and PSD: convex; its condition number sets gradient descent's speed (chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md)) |
| Logistic regression | *X*ᵀ diag(*p*ᵢ(1 − *p*ᵢ)) *X* | PSD: convex; Newton's method on it is iteratively reweighted least squares |
| Cross-entropy, with respect to the logits | diag(**p**) − **pp**ᵀ | PSD: the loss is convex in the logits, hence in the weights of any linear model |

For a deep network the exact Hessian is rarely needed. The *Gauss–Newton* approximation *J*ᵀ*H*ₗ*J*, with *J* the Jacobian of the network's outputs and *H*ₗ the Hessian of the loss in those outputs, is always PSD and underlies natural-gradient and K-FAC optimizers (chapter [1.9](09-optimization.md)).

### Example: the Gaussian maximum-likelihood covariance

The log-likelihood of n centred observations with sample covariance *S* under a Gaussian with covariance Σ is, up to constants, −(n/2) log det Σ − (n/2) tr(*S*Σ⁻¹). Writing it in terms of the precision matrix Λ = Σ⁻¹ makes it easy:

```math
\ell(\Lambda) = \tfrac{n}{2}\log\det\Lambda - \tfrac{n}{2}\mathop{\mathrm{tr}}(S\Lambda) \quad\Rightarrow\quad \nabla_{\Lambda}\,\ell = \tfrac{n}{2}\big(\Lambda^{-1} - S\big) = 0 \quad\Rightarrow\quad \hat\Sigma = S
```

The maximum-likelihood covariance is the sample covariance with divisor n. The Python layer confirms that the gradient is zero there (4.1 × 10⁻⁶, finite-difference noise) and large (36.3) a little way off.

### Implicit differentiation

Sometimes the quantity you want to differentiate is defined only as the solution of an equation *F*(**x**, θ) = **0**, such as the output of a solver. The *implicit function theorem* says that, where ∂*F*/∂**x** is invertible,

```math
\frac{d\mathbf{x}}{d\theta} = -\Big(\frac{\partial F}{\partial \mathbf{x}}\Big)^{-1} \frac{\partial F}{\partial \theta}
```

without differentiating through the solver's iterations. For (*A* + *tI*)**x** = **c**, *F* = (*A* + *tI*)**x** − **c** gives d**x**/d*t* = −(*A* + *tI*)⁻¹**x**, which matches central differences to 2.4 × 10⁻¹¹. The same theorem powers gradients with respect to ridge penalties and other hyperparameters, deep equilibrium models, and differentiable optimization layers, all at the cost of one extra linear solve.

## [L4] Rust: a linear layer and softmax cross-entropy

The crate `linlayer` implements the two derivations every classifier needs, on top of chapter [1.2](02-vectors-and-matrices.md)'s matrix type: a linear layer with `forward` and `backward`, and softmax cross-entropy with its gradient (*P* − *Y*)/n. The softmax subtracts each row's maximum and the loss is computed as log-sum-exp minus the true score, so logits of 1,000 do not overflow. The tests compare the backward pass with central differences for the weights, the inputs and the bias; the example trains a three-class classifier with it. Rust 1.100.1, edition 2024, depending only on the local `matrix` crate.

```rust
//! Chapter 1.5: a linear layer and softmax cross-entropy with hand-derived
//! backward passes, built on the `matrix` crate from chapter 1.2.
//!
//! Shapes follow the series convention: a batch X is n x d (one example per row),
//! W is d x k, b has length k, logits Z = X W + b are n x k.

use matrix::{Matrix, ShapeError};

/// Row-wise softmax, computed stably by subtracting each row's maximum.
pub fn softmax_rows(z: &Matrix) -> Matrix {
    let (n, k) = z.shape();
    let mut p = Matrix::zeros(n, k);
    for i in 0..n {
        let max = (0..k).map(|j| z[(i, j)]).fold(f64::NEG_INFINITY, f64::max);
        let mut sum = 0.0;
        for j in 0..k {
            let e = (z[(i, j)] - max).exp();
            p[(i, j)] = e;
            sum += e;
        }
        for j in 0..k {
            p[(i, j)] /= sum;
        }
    }
    p
}

/// Mean cross-entropy -log softmax(z_i)[y_i], computed as logsumexp(z_i) - z_i[y_i].
pub fn cross_entropy(z: &Matrix, labels: &[usize]) -> f64 {
    let (n, k) = z.shape();
    assert_eq!(labels.len(), n, "one label per row");
    let mut total = 0.0;
    for (i, &y) in labels.iter().enumerate() {
        assert!(y < k, "label {y} out of range for {k} classes");
        let max = (0..k).map(|j| z[(i, j)]).fold(f64::NEG_INFINITY, f64::max);
        let lse = max + (0..k).map(|j| (z[(i, j)] - max).exp()).sum::<f64>().ln();
        total += lse - z[(i, y)];
    }
    total / n as f64
}

/// Gradient of the mean cross-entropy with respect to the logits: (P - Y) / n.
pub fn cross_entropy_backward(z: &Matrix, labels: &[usize]) -> Matrix {
    let (n, _) = z.shape();
    let mut g = softmax_rows(z);
    for (i, &y) in labels.iter().enumerate() {
        g[(i, y)] -= 1.0;
    }
    let (rows, cols) = g.shape();
    for i in 0..rows {
        for j in 0..cols {
            g[(i, j)] /= n as f64;
        }
    }
    g
}

/// Gradients of a scalar loss with respect to a linear layer's parameters and input.
pub struct Grads {
    pub dw: Matrix,
    pub db: Vec<f64>,
    pub dx: Matrix,
}

pub struct Linear {
    pub w: Matrix,
    pub b: Vec<f64>,
}

impl Linear {
    pub fn new(w: Matrix, b: Vec<f64>) -> Result<Self, ShapeError> {
        if w.shape().1 != b.len() {
            return Err(ShapeError {
                left: w.shape(),
                right: (b.len(), 1),
                op: "pair weights with bias",
            });
        }
        Ok(Linear { w, b })
    }

    /// Z = X W + b, with b added to every row.
    pub fn forward(&self, x: &Matrix) -> Result<Matrix, ShapeError> {
        let mut z = x.matmul(&self.w)?;
        let (n, k) = z.shape();
        for i in 0..n {
            for j in 0..k {
                z[(i, j)] += self.b[j];
            }
        }
        Ok(z)
    }

    /// Given dL/dZ (n x k): dW = X^T dZ, db = column sums of dZ, dX = dZ W^T.
    pub fn backward(&self, x: &Matrix, dz: &Matrix) -> Result<Grads, ShapeError> {
        let dw = x.transpose().matmul(dz)?;
        let dx = dz.matmul(&self.w.transpose())?;
        let (n, k) = dz.shape();
        let db = (0..k).map(|j| (0..n).map(|i| dz[(i, j)]).sum()).collect();
        Ok(Grads { dw, db, dx })
    }
}
```

The test module (in the [code bundle](code/)) builds pseudo-random matrices, checks that softmax rows sum to 1 even for logits near 1,000, and compares `backward` with central differences: the largest discrepancy allowed for d*W*, d*X* and d**b** is 10⁻⁸, and all three pass. A test also confirms that mismatched shapes are reported as errors rather than panics.

The example trains softmax regression on three Gaussian blobs of 100 points each, centred at (0, 2), (−2, −1) and (2, −1), using nothing but the functions above and plain gradient descent:

```rust
//! Softmax regression on three Gaussian blobs, trained with the hand-derived backward pass.
//! Run with: cargo run --release

use linlayer::{Linear, cross_entropy, cross_entropy_backward};
use matrix::Matrix;

/// Standard normal samples from a small LCG plus the Box-Muller transform.
struct Normal(u64);
impl Normal {
    fn uniform(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    }
    fn sample(&mut self) -> f64 {
        let (u1, u2) = (self.uniform(), self.uniform());
        (-2.0 * u1.ln()).sqrt() * (2.0 * std::f64::consts::PI * u2).cos()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let centers = [(0.0, 2.0), (-2.0, -1.0), (2.0, -1.0)];
    let per_class = 100;
    let n = per_class * centers.len();
    let mut rng = Normal(7);
    let mut data = Vec::with_capacity(n * 2);
    let mut labels = Vec::with_capacity(n);
    for (c, &(cx, cy)) in centers.iter().enumerate() {
        for _ in 0..per_class {
            data.push(cx + rng.sample());
            data.push(cy + rng.sample());
            labels.push(c);
        }
    }
    let x = Matrix::from_vec(n, 2, data)?;
    let mut layer = Linear::new(Matrix::zeros(2, 3), vec![0.0; 3])?;
    let lr = 0.5;
    for step in 0..=300 {
        let z = layer.forward(&x)?;
        if step % 50 == 0 {
            println!("step {step:3}: loss {:.4}", cross_entropy(&z, &labels));
        }
        let grads = layer.backward(&x, &cross_entropy_backward(&z, &labels))?;
        for i in 0..2 {
            for j in 0..3 {
                layer.w[(i, j)] -= lr * grads.dw[(i, j)];
            }
        }
        for (b, db) in layer.b.iter_mut().zip(&grads.db) {
            *b -= lr * db;
        }
    }
    let z = layer.forward(&x)?;
    let correct = (0..n)
        .filter(|&i| {
            let pred = (0..3)
                .max_by(|&a, &b| z[(i, a)].total_cmp(&z[(i, b)]))
                .unwrap();
            pred == labels[i]
        })
        .count();
    println!(
        "training accuracy: {correct}/{n} = {:.3}",
        correct as f64 / n as f64
    );
    Ok(())
}
```

Output:

```text
step   0: loss 1.0986
step  50: loss 0.1692
step 100: loss 0.1575
step 150: loss 0.1538
step 200: loss 0.1523
step 250: loss 0.1515
step 300: loss 0.1511
training accuracy: 282/300 = 0.940
```

The starting loss is exactly log 3 = 1.0986, the cross-entropy of a model that gives each of three classes probability 1/3, a useful sanity check for any classifier at initialization. The loss then falls quickly and levels off: the blobs overlap, so no linear boundary separates them perfectly, and 94% is about what the data allow.

## [L5] Architecture and trade-offs

The derivations above are not only for understanding. They determine the compute bill, the memory footprint and the kernel design of every training system.

### Compute: why a training step costs about three forward passes

For a linear layer the forward pass is one matrix product and the backward pass is two of the same size (d*X* and d*W*), so a full training step costs about three forward passes; the measured backward-to-forward ratio here was 1.8 to 2.1. Since dense layers dominate large models, this gives the standard estimate that training a transformer with N parameters costs about 6N floating-point operations per token, 2N forward and 4N backward, the rule used in scaling-law papers and in capacity planning. Inference costs about 2N per token, which is why serving and training budgets differ by roughly a factor of three per token processed.

### Memory: what the backward pass must keep

Each gradient formula needs values from the forward pass: d*W* = *X*ᵀ*G* needs the layer's input *X*, the softmax backward needs *P*, the ReLU backward needs the sign of its input. These stored *activations* usually take more memory than the weights themselves, and they grow with batch size and sequence length. Attention is the extreme case: *P* is T×T per head, so storing it for a 32,768-token sequence means about a billion numbers per head per layer. Three standard responses:

| Technique | Idea | Trade-off |
| --- | --- | --- |
| Gradient checkpointing | Store activations only at some layers and recompute the rest during the backward pass (chapter [1.6](06-automatic-differentiation.md)) | Roughly one extra forward pass of compute for a large memory saving |
| Fused attention kernels (FlashAttention) | Never store *P*; recompute it block by block in the backward pass from saved row statistics | More arithmetic, far less memory traffic; usually faster overall on GPUs |
| Lower-precision activations | Store activations in 16-bit formats (chapter [1.12](12-numerical-computing.md)) | Halves memory; needs care with sums and losses |

The attention backward pass derived above contains the identity that makes the fused approach work. The row sums rᵢ = Σⱼ *P*ᵢⱼ(∂*L*/∂*P*)ᵢⱼ equal the dot product of row i of *G* with row i of the output *O*, because Σⱼ *P*ᵢⱼ (*GV*ᵀ)ᵢⱼ = Σₖ *G*ᵢₖ (*PV*)ᵢₖ. So the backward pass can compute them from *O* and *G*, both T × d, without storing the T×T matrix *P*; FlashAttention (Dao and colleagues, 2022) is built on this.

### Reverse or forward: which products to compute

For a function from n inputs to m outputs, a vector–Jacobian product (reverse mode) gives one row of information per pass and a Jacobian–vector product (forward mode) one column. Training has m = 1 (a scalar loss) and n in the billions, so reverse mode wins by a factor of n. The choice flips for functions with few inputs and many outputs: sensitivities of a whole simulation output to a handful of physical parameters, or Jacobian–vector products inside Hessian–vector products, which are computed as forward-over-reverse (chapter [1.6](06-automatic-differentiation.md)).

### Conventions at system boundaries

Layout bugs cluster where code meets code. PyTorch's `nn.Linear` stores its weight as (out, in) and computes *XW*ᵀ; Flax's `Dense` stores its kernel as (in, out) and computes *XW*. Porting weights between frameworks, or between a paper's equations and an implementation, therefore needs an explicit transpose, and a model that “loads fine” but outputs garbage often has one missing. Shape assertions at load time and a single-example comparison against the reference implementation catch this in minutes.

### When to write gradients by hand

Automatic differentiation (chapter [1.6](06-automatic-differentiation.md)) should produce almost every gradient. Write one by hand only when you have a reason: fusing operations into one kernel to save memory traffic, making a numerically delicate computation stable (log-sum-exp, softmax with cross-entropy), or defining a deliberate surrogate such as the straight-through estimator for quantization. In every such case, ship a gradient check with the code, as the Rust and Python layers do.

## Summary

- The derivative of any map between spaces of vectors or matrices is a linear map. The gradient of a scalar loss with respect to a variable is the array of the same shape that represents it through the inner product, d*f* = tr(*G*ᵀ d*X*) (the denominator layout used throughout this series).
- The differential method turns matrix calculus into algebra. Write d*f*, move d*X* to the right with the trace's cyclic property, and read off *G*. Four rules cover almost everything: d(*AXB*) = *A* d*X* *B*, the product rule, d(*X*⁻¹) = −*X*⁻¹ d*X* *X*⁻¹ and d log det *X* = tr(*X*⁻¹ d*X*).
- Five derivations recur across ML. Least squares and ridge regression lead to the normal equations. Softmax has the Jacobian diag(**p**) − **pp**ᵀ. Cross-entropy has the gradient **p** − **y** with respect to the logits. The linear layer has d*W* = *X*ᵀ*G*, d*X* = *GW*ᵀ and d**b** = column sums of *G*. Attention's backward pass follows from these.
- Jacobians are never formed. Their matrices are astronomically large (*I*ₖ ⊗ *X* would take 35 TB for one layer), while the vector–Jacobian products backpropagation needs cost about as much as the forward pass.
- A backward pass through a dense layer costs about two forward passes (measured: 1.8 to 2.1×). That gives the 6N-FLOPs-per-token rule for training. The backward pass also needs stored activations, which usually dominate training memory.
- Every hand-written gradient ships with a finite-difference check. Expect relative errors of 10⁻¹¹ to 10⁻⁹ in float64, as in both the Python and the Rust layers.

## Cheat sheet

Lower-case letters are vectors, upper-case letters are matrices, and *G* is the upstream gradient ∂*L*/∂(output).

| Function | Differential | Gradient |
| --- | --- | --- |
| aᵀx | aᵀ dx | a |
| xᵀAx | xᵀ(A + Aᵀ) dx | (A + Aᵀ)x |
| ‖Ax − b‖² | 2(Ax − b)ᵀA dx | 2Aᵀ(Ax − b) |
| tr(BX) | tr(B dX) | Bᵀ |
| tr(XᵀAX) | tr(Xᵀ(A + Aᵀ) dX) | (A + Aᵀ)X |
| ‖X‖²\_F | 2 tr(Xᵀ dX) | 2X |
| log det X | tr(X⁻¹ dX) | X⁻ᵀ |
| tr(BX⁻¹) | −tr(X⁻¹BX⁻¹ dX) | −X⁻ᵀBᵀX⁻ᵀ |
| p = softmax(z) | dp = (diag p − ppᵀ) dz | Jacobian diag p − ppᵀ |
| −log p\_y | (p − e\_y)ᵀ dz | p − e\_y |
| Y = XW + b | dY = dX W + X dW + 1 dbᵀ | dW = XᵀG, dX = GWᵀ, db = Gᵀ 1 |
| F(x, θ) = 0 defines x(θ) | (∂F/∂x) dx + (∂F/∂θ) dθ = 0 | dx/dθ = −(∂F/∂x)⁻¹ ∂F/∂θ |

Useful facts: tr(ABC) = tr(CAB) = tr(BCA); vec(AXB) = (Bᵀ ⊗ A) vec(X); a gradient always has the shape of its variable, so a shape mismatch is a sign of a wrong formula. Starting cross-entropy for k balanced classes is log k (log 3 = 1.0986).

## Exercises

1. **L3.** Derive the gradient of *f*(**w**) = ‖*X***w** − **y**‖² + λ‖**w**‖² with the differential method, set it to zero, and check your closed form with `num_grad` from the Python layer.
2. **L3.** Show that the gradient of the *mean* cross-entropy over a batch with respect to the logits is (*P* − *Y*)/n. Explain why a classifier with all-zero weights starts at loss log k.
3. **L3.** Add a ReLU after a linear layer, *H* = max(0, *Y*). Write its backward pass, implement it in NumPy and check it numerically. Which test inputs make the check fail, and why?
4. **L4.** Starting from *XX*⁻¹ = *I*, derive d(*X*⁻¹) and then the gradient of tr(*BX*⁻¹).
5. **L4.** Prove vec(*AXB*) = (*B*ᵀ ⊗ *A*) vec(*X*). Use it to write the Jacobian of *Z* = *XW* with respect to vec(*W*), and compute its size in bytes (float64) for n = 4,096 and d = k = 1,024.
6. **L4.** Derive the maximum-likelihood estimates of both the mean and the covariance of a Gaussian, and show the log-likelihood has a unique maximum in the precision matrix Λ.
7. **L4.** Extend the Rust crate `linlayer` to a two-layer network (linear, ReLU, linear). Gradient-check it with the existing test helper and train it on the three blobs.
8. **L5.** Using the 6N rule, estimate the training compute for a 7-billion-parameter model trained on 2 trillion tokens, and the time on accelerators that sustain 400 TFLOP/s each.
9. **L5.** How much memory would it take to store the attention matrices *P* of one sequence of 32,768 tokens in a model with 32 layers of 32 heads, in a 16-bit format? What does a fused kernel store instead?

**Answer sketches.** (1) ∇*f* = 2*X*ᵀ(*X***w** − **y**) + 2λ**w** = 0 gives **w** = (*X*ᵀ*X* + λ*I*)⁻¹*X*ᵀ**y**; the script measures 2.9 × 10⁻¹⁵ there. (2) Each row contributes **p**ᵢ − **onehot(yᵢ)** and the mean divides by n; zero weights give equal logits, so **p** = 1/k and the loss is log k (1.0986 for k = 3, the Rust run's first line). (3) d*Y* = d*H* ⊙ 1\[*Y* > 0\]. The check fails for entries of *Y* within h of 0, where the function has a kink, so test inputs should keep entries away from 0. (4) d*X* *X*⁻¹ + *X* d(*X*⁻¹) = 0 gives d(*X*⁻¹) = −*X*⁻¹ d*X* *X*⁻¹. Then d tr(*BX*⁻¹) = −tr(*X*⁻¹*BX*⁻¹ d*X*), so the gradient is −*X*⁻ᵀ*B*ᵀ*X*⁻ᵀ. (5) Column j of *AXB* is Σᵢ *B*ᵢⱼ *A***x**ᵢ, which is block row j of (*B*ᵀ ⊗ *A*) applied to vec(*X*). The Jacobian is *I*ₖ ⊗ *X*, with 4,194,304 × 1,048,576 ≈ 4.4 × 10¹² entries, about 35 TB. (6) The mean's gradient ΛΣᵢ(**x**ᵢ − **μ**) vanishes at the sample mean; the covariance follows as in the L4 layer. log det is strictly concave on positive definite matrices and tr(*S*Λ) is linear, so ℓ is strictly concave and its stationary point is the unique maximum. (7) The gradient check should pass at about 10⁻⁸. Expect little gain in accuracy, because the overlap between the blobs, not the model, is what limits it. (8) 6 × 7 × 10⁹ × 2 × 10¹² = 8.4 × 10²² FLOPs, about 2.1 × 10⁸ accelerator-seconds or 2,400 accelerator-days, for example 1,000 accelerators for under three days at full utilization. (9) 32,768² ≈ 1.07 × 10⁹ entries per head per layer, × 1,024 head-layers × 2 bytes ≈ 2.2 TB. A fused kernel stores only the output and one log-sum-exp per row, and recomputes *P* block by block in the backward pass.

## Interview questions

**L3. What is the gradient of softmax cross-entropy with respect to the logits?** **p** − **y**: predicted probabilities minus the one-hot target. The log in the loss cancels the exponential in the softmax, which is also why frameworks fuse the two into one numerically stable operation instead of differentiating them separately.

**L3. A linear layer computes Y = XW + b. What are the gradients and their shapes?** d*W* = *X*ᵀ*G* (the shape of *W*), d*X* = *GW*ᵀ (the shape of *X*), d**b** = the column sums of *G*. If you forget the formula, the shapes force it: there is only one way to multiply *X* and *G* into a d × k matrix.

**L4. Why does no autodiff framework compute Jacobians of layers?** They are enormous (for *Z* = *XW* the Jacobian is *I*ₖ ⊗ *X*, terabytes for one realistic layer) and mostly structured zeros. Backpropagation needs only vector–Jacobian products, which each layer computes directly in about the cost of its forward pass.

**L4. Derive the gradient of log det X.** det(*X* + *H*) = det *X* det(*I* + *X*⁻¹*H*) and det(*I* + *E*) ≈ 1 + tr *E*, so d log det *X* = tr(*X*⁻¹ d*X*) and the gradient is *X*⁻ᵀ, which is *X*⁻¹ for symmetric *X*.

**L4. What is implicit differentiation and when would you use it?** When **x** is defined by *F*(**x**, θ) = **0**, for example as the output of a solver, the implicit function theorem gives d**x**/dθ = −(∂*F*/∂**x**)⁻¹ ∂*F*/∂θ. It costs one linear solve and needs no unrolling of the solver, which is why it is used for hyperparameter gradients, deep equilibrium models and optimization layers.

**L5. Why is training compute estimated as 6N FLOPs per token?** The forward pass through dense layers costs about 2N (one multiply and one add per parameter). The backward pass needs two products of the same size per layer, for the input gradient and the weight gradient, so about 4N more.

**L5. What dominates GPU memory in training a large model, and what can you do about it?** Usually the activations stored for the backward pass, more than the weights. You can recompute them instead of storing them (checkpointing). You can use fused kernels such as FlashAttention that never store the T×T attention matrix. You can store activations in 16-bit formats. Or you can shard them across devices.

**L5. You port a model's weights from PyTorch to JAX and the outputs are garbage, but there are no errors. What do you check first?** Layout. PyTorch's `nn.Linear` stores weights as (out, in) and Flax's `Dense` as (in, out), so square layers load without complaint and are silently transposed. Compare one example layer by layer against the reference to find the first divergence.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L3 | Terence Parr and Jeremy Howard, [The Matrix Calculus You Need For Deep Learning](https://arxiv.org/abs/1802.01528) (2018) | A gentle, deep-learning-oriented path from scalar derivatives to vector and matrix rules |
| L3 | Justin Johnson, [Derivatives, Backpropagation, and Vectorization](https://cs231n.stanford.edu/handouts/derivatives.pdf) (CS231n handout, 2017) | Short; derives backpropagation through a linear layer without forming the Jacobian |
| L3–L4 | Kaare Brandt Petersen and Michael Syskind Pedersen, [The Matrix Cookbook](https://www.math.uwaterloo.ca/~hwolkowi/matrixcookbook.pdf) (2012 version) | The standard lookup table of identities; check its layout conventions before copying a formula |
| L4 | Jan R. Magnus and Heinz Neudecker, *Matrix Differential Calculus with Applications in Statistics and Econometrics*, 3rd edition (Wiley, 2019) | The rigorous source of the differential method used in this chapter |
| L4 | [matrixcalculus.org](https://www.matrixcalculus.org/) (Soeren Laue and Philipp Lucas) | Computes matrix derivatives symbolically; a quick way to check a derivation |
| L5 | Tri Dao and colleagues, [FlashAttention](https://arxiv.org/abs/2205.14135) (2022) | Attention's backward pass with recomputation instead of stored probabilities |
| L5 | Jared Kaplan and colleagues, [Scaling Laws for Neural Language Models](https://arxiv.org/abs/2001.08361) (2020) | Where the 6N-per-token training compute estimate is set out |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.4 Calculus](04-calculus.md) · [1.6 Automatic differentiation →](06-automatic-differentiation.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
