# 1.2 Vectors and matrices

[Contents](../README.md) · [Part I](README.md) · [← 1.1 Math warm-up](01-math-warm-up.md) · [1.3 Linear algebra in depth →](03-linear-algebra-in-depth.md) · [Code](code/)

Every dataset in machine learning is stored as vectors and matrices, and nearly every model is built from matrix products. This chapter covers the operations you need to read and write that code: adding and scaling vectors, dot products and lengths, multiplying matrices, inverting them, and knowing when a system of equations has a solution. It ends with a Rust matrix type that shows why the order of three nested loops can change speed by a factor of eight.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea | Picture a vector as an arrow and as a row of a spreadsheet, and a matrix as a table and as a machine that moves vectors |
| L2 | + Vectors, matrices, inverses and rank, worked example, Python | Compute dot products, norms, products, inverses and ranks by hand and in NumPy; read shapes in ML code |
| L3 | + Derivations, in practice, Rust | Prove Cauchy–Schwarz and the projection formula; avoid the shape, broadcasting and inversion bugs that break real systems; explain why loop order and memory layout matter |

Prerequisites: chapter [1.1](01-math-warm-up.md) (sets, functions, sums). Chapter [1.3](03-linear-algebra-in-depth.md) continues with eigenvalues and the SVD.

## [L1] The big idea: data are lists of numbers, and models move them

Picture a spreadsheet of houses. Each row describes one house with the same few numbers: size in square metres, number of rooms, age in years. One row, such as (120, 4, 15), is a *vector*: an ordered list of numbers. The whole sheet, with one row per house, is a *matrix*: a rectangular table of numbers.

A vector has two pictures, and both are useful:

- **A list.** (120, 4, 15) is three measurements of one house. Lists of thousands of numbers are normal: a 28-by-28 grey image is a vector of 784 pixel values, and a word inside a language model is a vector of a few thousand numbers.
- **An arrow.** With two numbers, (3, 4) is an arrow from the origin to the point 3 across and 4 up. Its length is 5, and it points in a direction. With 784 numbers you cannot draw the arrow, but length and direction still make sense, and that is how ML measures how far apart or how similar two things are.

A matrix also has two pictures. It is a table of data, and it is a machine: multiplying a vector by a matrix produces a new vector, stretching, rotating or squashing it. A linear model's prediction for every house at once is a single matrix-vector product, and a neural network is a chain of such products with simple functions in between. Learning to read and compute these products is the skill this chapter builds.

## [L2] Vectors: operations, dot product, norms and angles

A vector **x** ∈ ℝⁿ is an ordered list of n real numbers, its *components* x₁, …, xₙ. In this series vectors are columns unless stated, so **x**ᵀ (“x transpose”) is the same numbers laid out as a row. Throughout this section **u** = (3, 4) and **v** = (1, 2); every number quoted comes from the Python layer.

### Adding, scaling and combining

Vectors of the same length add component by component, and a number (a *scalar*) multiplies every component: **u** + **v** = (4, 6) and 2**u** = (6, 8). Geometrically, adding puts arrows head to tail and scaling stretches an arrow.

A *linear combination* of vectors is a sum of scaled copies, *a*₁**v**₁ + … + *a*ₖ**v**ₖ. Three ideas follow from it:

- The *span* of a set of vectors is every linear combination of them. The span of (1, 0) and (0, 1) is the whole plane.
- Vectors are *linearly independent* when none of them is a combination of the others; equivalently, the only combination equal to **0** uses all-zero coefficients. (1, 2) and (2, 4) are dependent, since the second is twice the first.
- A *basis* of a space is an independent set that spans it, and the *dimension* is how many vectors any basis has. The *standard basis* of ℝⁿ is **e**₁, …, **e**ₙ, where **e**ᵢ has a 1 in place i and 0 elsewhere.

### The dot product

The *dot product* multiplies matching components and adds:

```math
\mathbf{u}^\top \mathbf{v} = \langle \mathbf{u}, \mathbf{v} \rangle = \sum_{i=1}^{n} u_i v_i \qquad \text{e.g. } (3, 4)\cdot(1, 2) = 3 + 8 = 11
```

It is symmetric, linear in each argument, and **x**ᵀ**x** ≥ 0 with equality only for **x** = **0**. Its geometric meaning is the reason it is everywhere in ML:

```math
\mathbf{u}^\top \mathbf{v} = \|\mathbf{u}\| \, \|\mathbf{v}\| \cos\theta
```

where θ is the angle between the arrows. A large positive dot product means “pointing the same way”, zero means *orthogonal* (at right angles), and negative means “pointing apart”. A linear model's score **w**ᵀ**x** is a dot product: it measures how much the input points along the weight vector.

### Norms: the length of a vector

A *norm* measures length. Any norm satisfies three rules: ‖**x**‖ ≥ 0 with equality only at **0**; ‖*a***x**‖ = |*a*| ‖**x**‖; and the *triangle inequality* ‖**x** + **y**‖ ≤ ‖**x**‖ + ‖**y**‖. Three norms do most of the work:

| Norm | Formula | For **u** = (3, 4) | Where ML uses it |
| --- | --- | --- | --- |
| L2, Euclidean | √(Σ xᵢ²) | 5 | Distances, ridge regularization, gradient clipping |
| L1, Manhattan | Σ \|xᵢ\| | 7 | Lasso regularization, which drives weights to exactly 0 |
| L∞, max | max \|xᵢ\| | 4 | Worst-case bounds, adversarial perturbations |

The distance between two vectors is the norm of their difference, ‖**u** − **v**‖. A *unit vector* has norm 1; dividing any nonzero vector by its norm gives the unit vector pointing the same way.

### Angles and cosine similarity

Rearranging the geometric formula gives the cosine of the angle, called *cosine similarity* when used to compare items:

```math
\cos\theta = \frac{\mathbf{u}^\top \mathbf{v}}{\|\mathbf{u}\| \, \|\mathbf{v}\|}
```

For **u** and **v** it is 11 / (5 × √5) = 0.9839, an angle of 10.30 degrees. Cosine similarity ignores length and compares direction only, which is what you want for text: a long document about models and a short one about models point the same way. Over the vocabulary \[model, data, train, cat, dog\], the word counts (3, 2, 1, 0, 0) and (1, 1, 1, 0, 0) have cosine 0.9258, while (3, 2, 1, 0, 0) and (0, 0, 0, 2, 3) share no words and have cosine exactly 0. Search engines and retrieval systems for language models rank results this way.

Two inequalities hold for every pair of vectors. The *Cauchy–Schwarz inequality*, |**u**ᵀ**v**| ≤ ‖**u**‖ ‖**v**‖, is what guarantees the cosine lies in \[−1, 1\]; the triangle inequality says a detour is never shorter than the direct path. Both are proved in the L3 layer.

### Projection

The *projection* of **v** onto the line through **u** is the point on that line closest to **v**:

```math
\mathop{\mathrm{proj}}_{\mathbf{u}} \mathbf{v} = \frac{\mathbf{u}^\top \mathbf{v}}{\mathbf{u}^\top \mathbf{u}} \, \mathbf{u} \qquad \text{e.g. } \tfrac{11}{25}(3, 4) = (1.32, 1.76)
```

What is left over, **v** − proj **v**, is orthogonal to **u**. This one idea, “the best approximation leaves an error at right angles”, is the geometry of least squares in chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md).

## [L2] Matrices: products, two views of A times x, transpose

A matrix *A* ∈ ℝ^(m×n) has m rows and n columns; *A*ᵢⱼ is the entry in row i, column j. Its *shape* m×n is the first thing to check in any matrix code. The running example is *A* = \[\[2, 1\], \[1, 3\]\], written row by row.

### Matrix times vector: two views

For **x** ∈ ℝⁿ, the product *A***x** is a vector in ℝᵐ. There are two equally correct ways to compute it, and fluent readers switch between them:

- **Row view.** Entry i of *A***x** is the dot product of row i with **x**. With **x** = (1, 2): (2·1 + 1·2, 1·1 + 3·2) = (4, 7).
- **Column view.** *A***x** is a linear combination of the columns of *A*, weighted by the entries of **x**: 1·(2, 1) + 2·(1, 3) = (4, 7).

The row view is how a linear model scores examples: each row of the data matrix *X* dotted with the weights **w** gives one prediction, so *X***w** scores the whole dataset in one product. The column view explains which outputs are possible at all: *A***x** can only land in the span of the columns.

### A matrix is a linear map

Multiplication by *A* respects linear combinations: *A*(*a***x** + *b***y**) = *a A***x** + *b A***y**. A function with that property is called *linear*, and every linear function from ℝⁿ to ℝᵐ is multiplication by some matrix. Column j of the matrix is where the basis vector **e**ⱼ lands, so a matrix is fully described by what it does to the unit arrows.

![Multiplying by A turns the unit square into a parallelogram five times its area. Corners computed in ch1_2_vectors_matrices.py · A = \[\[2, 1\], \[1, 3\]\]](images/02-1-multiplying-by-a-turns-the-unit.png)

*Corners computed in ch1\_2\_vectors\_matrices.py · A = [[2, 1], [1, 3]]*

The blue arrow lands on the first column of A and the orange arrow on the second. Every other unit square of the grid would move the same way and become a copy of the parallelogram. Its area, 5, is the determinant, introduced in the next section.

### Matrix times matrix

The product of an m×n matrix *A* and an n×p matrix *B* is the m×p matrix with entries

```math
(AB)_{ij} = \sum_{k=1}^{n} A_{ik} B_{kj}
```

the dot product of row i of *A* with column j of *B*. The inner sizes must match, and they disappear: (m×**n**)(**n**×p) gives m×p. Computing it takes m·n·p multiply-adds, which is why matrix multiplication dominates the cost of training neural networks.

The product means “do *B* first, then *A*”: (*AB*)**x** = *A*(*B***x**). That is why the rules are what they are:

| Property | Holds? | Example or reason |
| --- | --- | --- |
| Associative: (*AB*)*C* = *A*(*BC*) | Yes | Doing three moves in order does not depend on how you group them |
| Distributive: *A*(*B* + *C*) = *AB* + *AC* | Yes | Linearity |
| Commutative: *AB* = *BA* | No, in general | With *B* = \[\[0, −1\], \[1, 0\]\], a 90-degree rotation: *AB* = \[\[1, −2\], \[3, −1\]\] but *BA* = \[\[−1, −3\], \[2, 1\]\] |
| Identity: *AI* = *IA* = *A* | Yes | *I* has 1s on the diagonal and 0s elsewhere |

### Transpose and special matrices

The *transpose* *A*ᵀ swaps rows and columns: (*A*ᵀ)ᵢⱼ = *A*ⱼᵢ. Transposing a product reverses the order, (*AB*)ᵀ = *B*ᵀ*A*ᵀ, and a dot product is a 1×1 matrix product, **u**ᵀ**v**.

| Kind | Definition | Why it matters |
| --- | --- | --- |
| Diagonal | zeros off the diagonal | scales each axis separately; cheap to multiply and invert |
| Symmetric | *A* = *A*ᵀ | covariance matrices, *X*ᵀ*X*, Hessians; chapter [1.3](03-linear-algebra-in-depth.md) shows they have the nicest eigenvectors |
| Orthogonal | *Q*ᵀ*Q* = *I* | rotations and reflections; they preserve lengths and angles, and *Q*⁻¹ = *Q*ᵀ |
| Triangular | zeros above (or below) the diagonal | systems with them are solved by substitution, the last step of most solvers |

### The data matrix

In ML the most important matrix is the data matrix *X* ∈ ℝ^(n×d): n examples as rows, d features as columns. Three products appear constantly. *X***w** is one prediction per example. *X*ᵀ*X*, a d×d symmetric matrix, holds the dot products between feature columns and is the heart of least squares. *XX*ᵀ, an n×n matrix, holds the dot products between examples and is the starting point for kernel methods.

## [L2] Inverses, determinants, rank and solving systems

### Solving A x = b

A *linear system* asks: which **x** does *A* send to a given **b**? With *A* = \[\[2, 1\], \[1, 3\]\] and **b** = (5, 10), the equations are 2x₁ + x₂ = 5 and x₁ + 3x₂ = 10. Subtract twice the second from the first to eliminate x₁: −5x₂ = −15, so x₂ = 3 and then x₁ = 1. That procedure, *Gaussian elimination*, scaled up and made careful about rounding, is what `np.linalg.solve` does.

### The inverse

The *inverse* *A*⁻¹ undoes *A*: *A*⁻¹*A* = *AA*⁻¹ = *I*, so **x** = *A*⁻¹**b**. Only square matrices can have one, and only when their columns are independent; such a matrix is *invertible* or *nonsingular*. For 2×2 matrices there is a formula worth memorizing:

```math
\begin{bmatrix} a & b \\ c & d \end{bmatrix}^{-1} = \frac{1}{ad - bc} \begin{bmatrix} d & -b \\ -c & a \end{bmatrix}
\qquad
\begin{bmatrix} 2 & 1 \\ 1 & 3 \end{bmatrix}^{-1} = \frac{1}{5} \begin{bmatrix} 3 & -1 \\ -1 & 2 \end{bmatrix} = \begin{bmatrix} 0.6 & -0.2 \\ -0.2 & 0.4 \end{bmatrix}
```

Inverses of products reverse the order, (*AB*)⁻¹ = *B*⁻¹*A*⁻¹, for the same reason as transposes: to undo “B then A”, undo A first. The inverse is a tool for thinking and for derivations. In code you almost never form it; you solve the system instead, for reasons shown in the L3 layer.

### The determinant

The *determinant* det *A* of a square matrix is the factor by which *A* scales area (in 2D) or volume (in higher dimensions), with a minus sign if it flips orientation. For a 2×2 matrix it is *ad* − *bc*, so det *A* = 2·3 − 1·1 = 5, exactly the area of the parallelogram in the drawing above. Three facts carry most of its use:

- det(*AB*) = det *A* · det *B*, because scalings multiply.
- det *A* = 0 exactly when *A* squashes space into a lower dimension, which is exactly when *A* has no inverse.
- For a triangular matrix, the determinant is the product of the diagonal, which is how libraries compute it after elimination.

In ML the determinant appears inside the density of the multivariate Gaussian (chapter [1.7](07-probability.md)) and in normalizing flows, generative models that track how volume changes. Even there, code works with log det to avoid overflow.

### Rank

The *rank* of a matrix is the number of independent columns, which always equals the number of independent rows. It is the dimension of the *column space*, the set of all possible outputs *A***x**. The matrix *C* = \[\[1, 2, 3\], \[2, 4, 6\], \[1, 0, 1\]\] has rank 2: its second row is twice its first, and its third column equals the first plus the second.

The *null space* is the set of inputs that *A* sends to **0**. For *C* it contains (1, 1, −1), since 1·col₁ + 1·col₂ − 1·col₃ = **0**. Rank and null space are tied together by the *rank–nullity theorem*: for an m×n matrix, rank + dimension of the null space = n. Every input direction is either kept or crushed.

### What can happen when you solve

| Situation | What it means | What to do | Where in the series |
| --- | --- | --- | --- |
| Square, full rank (det ≠ 0) | Exactly one solution | `np.linalg.solve` | This chapter |
| **b** outside the column space, as in a tall data matrix with more examples than features | No exact solution | Find the **x** that makes *A***x** closest to **b**: least squares | Chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md) |
| A nonzero null space, as with more features than examples | Infinitely many solutions: add any null-space vector | Pick the one with the smallest norm, via the pseudo-inverse | Chapters [1.3](03-linear-algebra-in-depth.md) and [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md) |
| Nearly dependent columns | A solution exists but tiny changes in **b** move it a lot | Measure the condition number; regularize | Chapters [1.12](12-numerical-computing.md) and [12.2](../part-12-classical-machine-learning/02-regularization/README.md) |

## [L2] Worked example by hand: the best line through three points

This example uses every operation in the chapter, and it is a preview of least squares in chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md). Three points (x, y) are (0, 1), (1, 3) and (2, 4). No straight line passes through all three, so we look for the line y = w₀ + w₁x that comes closest.

**Step 1: write the data as a matrix.** Put a column of 1s (for the intercept w₀) next to the x values, and stack the y values into a vector:

```math
X = \begin{bmatrix} 1 & 0 \\ 1 & 1 \\ 1 & 2 \end{bmatrix}, \qquad \mathbf{y} = \begin{bmatrix} 1 \\ 3 \\ 4 \end{bmatrix}, \qquad \text{predictions} = X\mathbf{w}
```

*X***w** = **y** has no solution: three equations, two unknowns, and **y** is not in the column space of *X*.

**Step 2: use the projection idea.** The closest prediction leaves an error **r** = **y** − *X***w** that is orthogonal to every column of *X*, so *X*ᵀ**r** = **0**, which rearranges to *X*ᵀ*X***w** = *X*ᵀ**y**. Compute both sides with the row-times-column rule:

```math
X^\top X = \begin{bmatrix} 3 & 3 \\ 3 & 5 \end{bmatrix}, \qquad X^\top \mathbf{y} = \begin{bmatrix} 1 + 3 + 4 \\ 0 + 3 + 8 \end{bmatrix} = \begin{bmatrix} 8 \\ 11 \end{bmatrix}
```

**Step 3: invert the 2×2 matrix.** det(*X*ᵀ*X*) = 3·5 − 3·3 = 6, so

```math
\mathbf{w} = \frac{1}{6} \begin{bmatrix} 5 & -3 \\ -3 & 3 \end{bmatrix} \begin{bmatrix} 8 \\ 11 \end{bmatrix} = \frac{1}{6} \begin{bmatrix} 7 \\ 9 \end{bmatrix} = \begin{bmatrix} 1.1667 \\ 1.5 \end{bmatrix}
```

The best line is y = 1.1667 + 1.5x.

**Step 4: check.** The predictions are 1.1667, 2.6667 and 4.1667, so the residuals are −0.1667, 0.3333 and −0.1667. They add to 0, which is orthogonality to the column of 1s, and 0·(−0.1667) + 1·0.3333 + 2·(−0.1667) = 0, which is orthogonality to the x column. The Python layer prints the same numbers.

## [L2] Python with NumPy

NumPy stores vectors and matrices as *arrays* and runs their arithmetic in compiled code. The `@` operator is matrix multiplication; `*` is element-by-element multiplication, a common source of confusion. The script below computes every number quoted in this chapter. Tested with Python 3.15.2 and NumPy 2.5.5; timings are from the series' test machine (2-core Intel Xeon at 2.1 GHz, NumPy using OpenBLAS 0.3.34).

```python
"""Chapter 1.2 Vectors and matrices: every computation in the chapter.

Run:  python3 ch1_2_vectors_matrices.py
Tested with Python 3.15.2 and NumPy 2.5.5.
"""
import time

import numpy as np

np.set_printoptions(precision=4, suppress=True)

# --- 1. Vectors: add, scale, dot, norms, angle ----------------------------
u = np.array([3.0, 4.0])
v = np.array([1.0, 2.0])
print("u + v =", u + v, "| 2u =", 2 * u, "| u . v =", u @ v)
print("norms of u: L1 =", np.linalg.norm(u, 1), "L2 =", np.linalg.norm(u), "Linf =", np.linalg.norm(u, np.inf))
cos_uv = (u @ v) / (np.linalg.norm(u) * np.linalg.norm(v))
print(f"cos(angle) = {cos_uv:.4f}, angle = {np.degrees(np.arccos(cos_uv)):.2f} degrees")

# Cosine similarity of word-count vectors over the vocabulary [model, data, train, cat, dog].
doc_a = np.array([3, 2, 1, 0, 0])   # "model model model data data train"
doc_b = np.array([1, 1, 1, 0, 0])   # "model data train"
doc_c = np.array([0, 0, 0, 2, 3])   # "cat cat dog dog dog"


def cosine(a, b):
    return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b))


print(f"cosine(a, b) = {cosine(doc_a, doc_b):.4f} | cosine(a, c) = {cosine(doc_a, doc_c):.4f}")

# Cauchy-Schwarz |x . y| <= ||x|| ||y|| on 100,000 random pairs in R^50.
rng = np.random.default_rng(0)
X = rng.normal(size=(100_000, 50))
Y = rng.normal(size=(100_000, 50))
ratio = np.abs(np.sum(X * Y, axis=1)) / (np.linalg.norm(X, axis=1) * np.linalg.norm(Y, axis=1))
print(f"Cauchy-Schwarz: largest |x.y| / (|x||y|) over 100,000 pairs = {ratio.max():.4f}")

# Projection of v onto the line through u.
proj = (u @ v) / (u @ u) * u
print("projection of v onto u =", proj, "| residual . u =", abs(round(float((v - proj) @ u), 12)))

# --- 2. Matrices: two views of A @ x, products, transpose -----------------
A = np.array([[2.0, 1.0], [1.0, 3.0]])
B = np.array([[0.0, -1.0], [1.0, 0.0]])          # rotation by 90 degrees
x = np.array([1.0, 2.0])
row_view = np.array([A[0] @ x, A[1] @ x])           # dot each row with x
col_view = x[0] * A[:, 0] + x[1] * A[:, 1]          # combine the columns
print("\nA @ x =", A @ x, "| row view:", row_view, "| column view:", col_view)
print("AB =\n", A @ B, "\nBA =\n", B @ A)
print("(AB)^T == B^T A^T:", np.allclose((A @ B).T, B.T @ A.T))

# --- 3. Determinant, inverse, solving ------------------------------------
print("\ndet(A) =", round(np.linalg.det(A), 6), "| inverse of A =\n", np.linalg.inv(A))
b = np.array([5.0, 10.0])
print("solve A z = b:", np.linalg.solve(A, b))
corners = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
print("unit square corners mapped by A:\n", corners @ A.T)

# Rank and null space.
C = np.array([[1.0, 2.0, 3.0], [2.0, 4.0, 6.0], [1.0, 0.0, 1.0]])
print("\nrank(C) =", np.linalg.matrix_rank(C))
null_vec = np.array([1.0, 1.0, -1.0])
print("C @ (1, 1, -1) =", C @ null_vec)

# solve() versus inv() on a badly conditioned matrix (the 12 x 12 Hilbert matrix).
n = 12
H = 1.0 / (np.arange(n)[:, None] + np.arange(n)[None, :] + 1.0)
z_true = np.ones(n)
rhs = H @ z_true
z_solve = np.linalg.solve(H, rhs)
z_inv = np.linalg.inv(H) @ rhs
print(f"Hilbert 12x12: residual |Hz - b| solve = {np.linalg.norm(H @ z_solve - rhs):.1e}, "
      f"inv = {np.linalg.norm(H @ z_inv - rhs):.1e}")
print(f"  error in z: solve = {np.linalg.norm(z_solve - z_true):.1e}, inv = {np.linalg.norm(z_inv - z_true):.1e}, "
      f"condition number = {np.linalg.cond(H):.1e}")

# --- 4. Shapes and broadcasting ------------------------------------------
y = np.array([1.0, 2.0, 3.0])            # shape (3,)
y_hat = np.array([[1.5], [2.0], [2.0]])  # shape (3, 1), e.g. a model's column output
print("\nshapes:", y.shape, y_hat.shape, "-> (y - y_hat) has shape", (y - y_hat).shape)
print("wrong MSE (broadcast to 3x3):", round(float(np.mean((y - y_hat) ** 2)), 4),
      "| right MSE:", round(float(np.mean((y - y_hat.ravel()) ** 2)), 4))

# --- 5. Why vectorize: loops versus NumPy ----------------------------------
a = rng.normal(size=1_000_000)
c = rng.normal(size=1_000_000)
t0 = time.perf_counter()
s = 0.0
for i in range(a.size):
    s += a[i] * c[i]
t_loop = time.perf_counter() - t0
t0 = time.perf_counter()
s_np = a @ c
t_np = time.perf_counter() - t0
print(f"\ndot of 1e6: loop {t_loop * 1e3:.0f} ms, NumPy {t_np * 1e3:.2f} ms, "
      f"same answer: {np.isclose(s, s_np)}")

m = 100
P = rng.normal(size=(m, m))
Q = rng.normal(size=(m, m))
t0 = time.perf_counter()
R = [[sum(P[i, k] * Q[k, j] for k in range(m)) for j in range(m)] for i in range(m)]
t_loop = time.perf_counter() - t0
t0 = time.perf_counter()
R_np = P @ Q
t_np = time.perf_counter() - t0
print(f"100x100 matmul: loop {t_loop * 1e3:.0f} ms, NumPy {t_np * 1e3:.3f} ms, "
      f"max diff {np.max(np.abs(np.array(R) - R_np)):.1e}")

# --- 6. A batch of examples is a matrix: predictions for many inputs at once
X_batch = rng.normal(size=(5, 3))       # 5 examples, 3 features
w = np.array([0.5, -1.0, 2.0])
bias = 0.1
print("\npredictions X w + b for a batch of 5:", X_batch @ w + bias)

# --- 7. Worked example: the best line through three points ----------------
Xd = np.array([[1.0, 0.0], [1.0, 1.0], [1.0, 2.0]])   # column of ones (intercept), then x
yd = np.array([1.0, 3.0, 4.0])
G = Xd.T @ Xd
print("\nX^T X =\n", G, "\nX^T y =", Xd.T @ yd, "| det(X^T X) =", round(np.linalg.det(G), 6))
w_hat = np.linalg.solve(G, Xd.T @ yd)
resid = yd - Xd @ w_hat
print("w =", w_hat, "| residuals =", resid, "| X^T residuals =", np.round(Xd.T @ resid, 12) + 0.0)
```

Output:

```text
u + v = [4. 6.] | 2u = [6. 8.] | u . v = 11.0
norms of u: L1 = 7.0 L2 = 5.0 Linf = 4.0
cos(angle) = 0.9839, angle = 10.30 degrees
cosine(a, b) = 0.9258 | cosine(a, c) = 0.0000
Cauchy-Schwarz: largest |x.y| / (|x||y|) over 100,000 pairs = 0.5987
projection of v onto u = [1.32 1.76] | residual . u = 0.0

A @ x = [4. 7.] | row view: [4. 7.] | column view: [4. 7.]
AB =
 [[ 1. -2.]
 [ 3. -1.]] 
BA =
 [[-1. -3.]
 [ 2.  1.]]
(AB)^T == B^T A^T: True

det(A) = 5.0 | inverse of A =
 [[ 0.6 -0.2]
 [-0.2  0.4]]
solve A z = b: [1. 3.]
unit square corners mapped by A:
 [[0. 0.]
 [2. 1.]
 [3. 4.]
 [1. 3.]]

rank(C) = 2
C @ (1, 1, -1) = [0. 0. 0.]
Hilbert 12x12: residual |Hz - b| solve = 6.0e-16, inv = 2.4e-01
  error in z: solve = 4.5e-01, inv = 9.4e+00, condition number = 1.6e+16

shapes: (3,) (3, 1) -> (y - y_hat) has shape (3, 3)
wrong MSE (broadcast to 3x3): 0.75 | right MSE: 0.4167

dot of 1e6: loop 181 ms, NumPy 0.74 ms, same answer: True
100x100 matmul: loop 181 ms, NumPy 0.091 ms, max diff 2.1e-14

predictions X w + b for a batch of 5: [-0.3321  2.0046 -3.5819 -4.4475  1.2939]

X^T X =
 [[3. 3.]
 [3. 5.]] 
X^T y = [ 8. 11.] | det(X^T X) = 6.0
w = [1.1667 1.5   ] | residuals = [-0.1667  0.3333 -0.1667] | X^T residuals = [0. 0.]
```

**Reading it.**

- The Cauchy–Schwarz ratio never exceeds 1, as the theorem promises. It never even gets close: the largest of 100,000 random pairs in 50 dimensions is 0.5987, because random directions in many dimensions are nearly orthogonal. Chapter [1.11](11-high-dimensional-geometry.md) explains this surprise.
- The two views of *A***x** and the transpose rule agree with the hand computations above.
- The Hilbert lines are a warning about inverses. `solve` returns an answer whose residual is at rounding level (6 × 10⁻¹⁶), while multiplying by `inv(H)` leaves a residual of 0.24. Neither recovers the true **z** well, because a condition number of 1.6 × 10¹⁶ means the problem itself amplifies rounding errors by that factor (chapter [1.12](12-numerical-computing.md)).
- The broadcasting lines show a silent bug: subtracting a (3, 1) column from a (3,) vector produces a 3×3 table, and the “MSE” of 0.75 is wrong. The right value is 0.4167.
- Across four runs, the Python loop took 160–181 ms for a dot product of length 10⁶ against 0.7–1.0 ms for NumPy, roughly 200 times slower. For a 100×100 product the loop took 172–201 ms against about 0.1 ms, nearly 2,000 times slower.

## [L3] Derivations

Each result below is short to prove, and each proof contains an idea that returns later in the series.

### Why matrix multiplication is defined this way

Apply *B* to **x**, then *A* to the result, and collect terms:

```math
\big(A(B\mathbf{x})\big)_i = \sum_{j} A_{ij} \Big(\sum_{k} B_{jk} x_k\Big) = \sum_{k} \Big(\sum_{j} A_{ij} B_{jk}\Big) x_k
```

The bracket on the right is exactly (*AB*)ᵢₖ. The product rule is therefore not a convention but the only definition that makes (*AB*)**x** = *A*(*B***x**). Associativity follows at once, since applying three maps in order does not depend on bracketing.

### The transpose of a product

Entry by entry: ((*AB*)ᵀ)ᵢⱼ = (*AB*)ⱼᵢ = Σₖ *A*ⱼₖ*B*ₖᵢ = Σₖ (*B*ᵀ)ᵢₖ(*A*ᵀ)ₖⱼ = (*B*ᵀ*A*ᵀ)ᵢⱼ. The same reversal holds for inverses: (*B*⁻¹*A*⁻¹)(*AB*) = *B*⁻¹(*A*⁻¹*A*)*B* = *I*.

### Cauchy–Schwarz

**Claim.** For all **x**, **y** ∈ ℝⁿ, |**x**ᵀ**y**| ≤ ‖**x**‖ ‖**y**‖, with equality exactly when one is a multiple of the other.

**Proof.** If **y** = **0** both sides are 0. Otherwise, a squared length is never negative, so for every real t:

```math
0 \le \|\mathbf{x} - t\mathbf{y}\|^2 = \|\mathbf{x}\|^2 - 2t\,\mathbf{x}^\top\mathbf{y} + t^2 \|\mathbf{y}\|^2
```

Choose the t that makes the right side smallest, t = **x**ᵀ**y** / ‖**y**‖². Substituting gives 0 ≤ ‖**x**‖² − (**x**ᵀ**y**)²/‖**y**‖², which rearranges to the claim. Equality forces ‖**x** − t**y**‖ = 0, that is **x** = t**y**. ∎

The trick, “expand a square that cannot be negative and pick the best parameter”, reappears in the proof of the bias–variance decomposition and in the analysis of gradient descent.

**The triangle inequality follows.** ‖**x** + **y**‖² = ‖**x**‖² + 2**x**ᵀ**y** + ‖**y**‖² ≤ ‖**x**‖² + 2‖**x**‖‖**y**‖ + ‖**y**‖² = (‖**x**‖ + ‖**y**‖)².

### The projection formula

The closest point to **v** on the line {t**u**} minimizes ‖**v** − t**u**‖² = ‖**v**‖² − 2t **u**ᵀ**v** + t² **u**ᵀ**u**, a parabola in t with its lowest point at t = **u**ᵀ**v** / **u**ᵀ**u**. At that t the residual is orthogonal to the line: **u**ᵀ(**v** − t**u**) = **u**ᵀ**v** − **u**ᵀ**v** = 0.

The same argument with a whole subspace instead of a line gives the general result used in least squares. If the columns of *X* are independent, the closest point to **y** in the column space of *X* is *X***w** with *X*ᵀ*X***w** = *X*ᵀ**y**, and the matrix that performs the projection is

```math
P = X (X^\top X)^{-1} X^\top, \qquad P^2 = P, \qquad P^\top = P
```

The worked example above is this formula with a 3×2 matrix.

### Row rank equals column rank

Let *A* be m×n with column rank r, and let *C* be an m×r matrix whose columns are a basis of the column space. Every column of *A* is a combination of the columns of *C*, so *A* = *CR* for some r×n matrix *R*. Then every row of *A* is a combination of the r rows of *R*, so the row rank is at most r. Applying the same argument to *A*ᵀ gives the reverse inequality.

### Rank–nullity

Take a basis **n**₁, …, **n**ₖ of the null space of *A* and extend it to a basis of ℝⁿ with vectors **b**₁, …, **b**ₙ₋ₖ, n − k of them. Every output *A***x** is a combination of *A***b**₁, …, *A***b**ₙ₋ₖ, because the null vectors contribute **0**; and those images are independent, since a combination of them equal to **0** would put a combination of the **b** vectors in the null space. So the rank is n − k.

## [L3] In practice: shapes, broadcasting, solve versus inverse, vectorization

Most linear-algebra bugs in ML code are not wrong formulas. They are right formulas applied to arrays of the wrong shape, computed in a way that loses accuracy, or written as loops that are hundreds of times too slow.

### Shape discipline

Adopt one convention and keep to it: data matrices are (n, d), examples first, and every batch of anything has the batch dimension first. Write the shape next to each array in a comment, and assert it where data enters a function. In the matrix product rule (m×n)(n×p) → m×p, a mismatch in the inner sizes raises an error at once, which is the good case. The dangerous case is a mismatch that does not raise anything.

### Broadcasting

NumPy, PyTorch and JAX *broadcast*: when two arrays have different shapes, sizes are compared from the right, and a dimension of size 1 is stretched to match the other. That makes `X - X.mean(axis=0)` subtract the column means from every row with no loop, which is useful. It also turns `y - y_hat`, with shapes (n,) and (n, 1), into an n×n table without any warning, as the Python layer showed: the reported MSE was 0.75 instead of 0.4167, and on real data such a bug can survive for weeks because the number still looks plausible. Defences: keep targets and predictions the same shape, flatten with `.ravel()` or `.reshape(-1)` at boundaries, use `keepdims=True` in reductions you broadcast back, and put a shape assertion in your tests.

### Solve, do not invert

To compute *A*⁻¹**b**, call `np.linalg.solve(A, b)`, never `np.linalg.inv(A) @ b`. Solving factorizes *A* once (an LU factorization costs about (2/3)n³ operations) and is *backward stable*: the answer is the exact solution of a problem within rounding error of yours. Forming the inverse costs about three times as much and carries no such guarantee; on the Hilbert matrix it left a residual about 4 × 10¹⁴ times larger. For symmetric positive definite matrices such as *X*ᵀ*X* + λ*I*, a Cholesky factorization (`scipy.linalg.cho_factor` and `cho_solve`) is cheaper still. For least squares, use `np.linalg.lstsq`, which avoids forming *X*ᵀ*X* altogether (chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md) explains why that matters).

### Vectorize, then think about memory

A Python loop pays interpreter overhead on every element; the measurements above put it at 200 to 2,000 times slower than the equivalent NumPy call. Express the work as whole-array operations (`@`, sums along an axis, `np.einsum` for anything more intricate) and let compiled libraries do the arithmetic. NumPy hands matrix products to a BLAS library (OpenBLAS here; Intel MKL or Apple Accelerate elsewhere), and GPU frameworks hand them to cuBLAS or similar.

Once code is vectorized, speed depends on how data sits in memory. NumPy stores arrays row by row by default (“C order”); Fortran and many linear-algebra libraries store them column by column. Transposing a NumPy array does not move any data, it only changes how indices map to memory, so a transposed array may be slow to walk row by row until you make a contiguous copy with `np.ascontiguousarray`. The Rust layer below measures how much memory order alone matters.

### Precision and sparsity

| Choice | Default | When to change it |
| --- | --- | --- |
| float64 | NumPy and scikit-learn | Keep it for classical ML and anything ill-conditioned |
| float32 | PyTorch and most deep learning | Half the memory, much faster on GPUs; usually accurate enough for training neural networks |
| bfloat16 or float16 | Large-model training and inference | Needs care with sums and losses; see mixed precision in chapter [1.12](12-numerical-computing.md) |
| Sparse (CSR, CSC) | Text, recommendation and graph data | Most entries are zero. A word-count matrix of 100,000 documents over a 50,000-word vocabulary is 40 GB as dense float64, but with 100 distinct words per document it is about 120 MB in CSR format (8 bytes per value plus 4 per column index) |

### Common bugs and their symptoms

| Bug | Symptom | Fix |
| --- | --- | --- |
| `*` used where `@` was meant | Shapes happen to match (square matrices) and the answer is silently wrong | Use `@` for matrix products; test against a hand-computed 2×2 case |
| (n,) minus (n, 1) | Loss looks reasonable but does not improve as expected | Match shapes; assert them |
| Explicit inverse | Small residuals in tests, large errors on real, correlated features | `solve`, `lstsq`, or a Cholesky factorization |
| Integer arrays | Division or in-place updates truncate (`a /= 2` fails on int arrays; `a //= 2` silently floors) | Convert to float at the boundary with `.astype(float)` |
| Python loops over rows | Training step takes seconds instead of milliseconds | Vectorize; profile before optimizing anything else |

## [L3] Rust: a checked matrix type and why loop order matters

The Rust crate below is about 250 lines with no dependencies (Rust 1.100.1, edition 2024). It is a teaching type, not a replacement for a library, and it makes two points. First, the type system can carry shape checks: every operation that can fail on shapes returns a `Result`, and the `*` operator panics with a readable message instead of reading the wrong memory. Second, the same arithmetic in a different loop order runs about seven times faster, purely because of how it walks through memory.

```rust
//! A small dense matrix type for chapter 1.2: row-major storage, checked shapes,
//! and two matrix-multiply loop orders to show why memory layout matters.

use std::fmt;
use std::ops::{Index, IndexMut, Mul};

/// Returned when two shapes cannot be combined.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ShapeError {
    pub left: (usize, usize),
    pub right: (usize, usize),
    pub op: &'static str,
}

impl fmt::Display for ShapeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "cannot {}: {}x{} with {}x{}",
            self.op, self.left.0, self.left.1, self.right.0, self.right.1
        )
    }
}

impl std::error::Error for ShapeError {}

/// A dense matrix stored row by row: entry (i, j) lives at data[i * cols + j].
#[derive(Debug, Clone, PartialEq)]
pub struct Matrix {
    rows: usize,
    cols: usize,
    data: Vec<f64>,
}

impl Matrix {
    pub fn zeros(rows: usize, cols: usize) -> Self {
        Matrix {
            rows,
            cols,
            data: vec![0.0; rows * cols],
        }
    }

    pub fn identity(n: usize) -> Self {
        let mut m = Matrix::zeros(n, n);
        for i in 0..n {
            m[(i, i)] = 1.0;
        }
        m
    }

    /// Build from row-major data; fails if the length does not match the shape.
    pub fn from_vec(rows: usize, cols: usize, data: Vec<f64>) -> Result<Self, ShapeError> {
        if data.len() != rows * cols {
            return Err(ShapeError {
                left: (rows, cols),
                right: (data.len(), 1),
                op: "build",
            });
        }
        Ok(Matrix { rows, cols, data })
    }

    pub fn shape(&self) -> (usize, usize) {
        (self.rows, self.cols)
    }

    pub fn transpose(&self) -> Matrix {
        let mut t = Matrix::zeros(self.cols, self.rows);
        for i in 0..self.rows {
            for j in 0..self.cols {
                t[(j, i)] = self[(i, j)];
            }
        }
        t
    }

    /// y = A x, computed as one dot product per row.
    pub fn matvec(&self, x: &[f64]) -> Result<Vec<f64>, ShapeError> {
        if x.len() != self.cols {
            return Err(ShapeError {
                left: self.shape(),
                right: (x.len(), 1),
                op: "multiply",
            });
        }
        Ok(self
            .data
            .chunks_exact(self.cols)
            .map(|row| dot(row, x))
            .collect())
    }

    fn check_mul(&self, other: &Matrix) -> Result<(), ShapeError> {
        if self.cols != other.rows {
            return Err(ShapeError {
                left: self.shape(),
                right: other.shape(),
                op: "multiply",
            });
        }
        Ok(())
    }

    /// Textbook i-j-k order: the inner loop walks down a column of `other`,
    /// jumping `other.cols` entries in memory at every step.
    pub fn matmul_ijk(&self, other: &Matrix) -> Result<Matrix, ShapeError> {
        self.check_mul(other)?;
        let (n, m, p) = (self.rows, self.cols, other.cols);
        let mut c = Matrix::zeros(n, p);
        for i in 0..n {
            for j in 0..p {
                let mut s = 0.0;
                for k in 0..m {
                    s += self.data[i * m + k] * other.data[k * p + j];
                }
                c.data[i * p + j] = s;
            }
        }
        Ok(c)
    }

    /// Same arithmetic in i-k-j order: the inner loop walks along rows of
    /// `other` and `c`, so memory is read in order and the compiler can vectorize.
    pub fn matmul(&self, other: &Matrix) -> Result<Matrix, ShapeError> {
        self.check_mul(other)?;
        let (m, p) = (self.cols, other.cols);
        let mut c = Matrix::zeros(self.rows, p);
        for (a_row, c_row) in self.data.chunks_exact(m).zip(c.data.chunks_exact_mut(p)) {
            for (&a_ik, b_row) in a_row.iter().zip(other.data.chunks_exact(p)) {
                for (c_ij, &b_kj) in c_row.iter_mut().zip(b_row) {
                    *c_ij += a_ik * b_kj;
                }
            }
        }
        Ok(c)
    }

    /// Largest absolute difference between two matrices of the same shape.
    pub fn max_abs_diff(&self, other: &Matrix) -> f64 {
        assert_eq!(self.shape(), other.shape(), "shapes differ");
        self.data
            .iter()
            .zip(&other.data)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max)
    }

    pub fn sum(&self) -> f64 {
        self.data.iter().sum()
    }
}

impl Index<(usize, usize)> for Matrix {
    type Output = f64;
    fn index(&self, (i, j): (usize, usize)) -> &f64 {
        assert!(
            i < self.rows && j < self.cols,
            "index ({i}, {j}) out of bounds"
        );
        &self.data[i * self.cols + j]
    }
}

impl IndexMut<(usize, usize)> for Matrix {
    fn index_mut(&mut self, (i, j): (usize, usize)) -> &mut f64 {
        assert!(
            i < self.rows && j < self.cols,
            "index ({i}, {j}) out of bounds"
        );
        &mut self.data[i * self.cols + j]
    }
}

/// `&a * &b` panics with a clear message on a shape mismatch;
/// use `a.matmul(&b)` to handle the error instead.
impl Mul for &Matrix {
    type Output = Matrix;
    fn mul(self, rhs: &Matrix) -> Matrix {
        self.matmul(rhs).unwrap_or_else(|e| panic!("{e}"))
    }
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    assert_eq!(a.len(), b.len(), "dot of vectors with different lengths");
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

pub fn norm(a: &[f64]) -> f64 {
    dot(a, a).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn m(rows: usize, cols: usize, v: &[f64]) -> Matrix {
        Matrix::from_vec(rows, cols, v.to_vec()).unwrap()
    }

    #[test]
    fn product_matches_hand_computation() {
        let a = m(2, 2, &[2.0, 1.0, 1.0, 3.0]);
        let b = m(2, 2, &[0.0, -1.0, 1.0, 0.0]);
        assert_eq!(&a * &b, m(2, 2, &[1.0, -2.0, 3.0, -1.0]));
        assert_eq!(&b * &a, m(2, 2, &[-1.0, -3.0, 2.0, 1.0]));
    }

    #[test]
    fn identity_and_transpose_rules() {
        let a = m(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
        let b = m(3, 2, &[1.0, 0.0, -1.0, 2.0, 0.5, 1.0]);
        assert_eq!(&a * &Matrix::identity(3), a);
        // (AB)^T = B^T A^T
        assert_eq!((&a * &b).transpose(), &b.transpose() * &a.transpose());
    }

    #[test]
    fn both_loop_orders_agree_and_multiply_is_associative() {
        let a = m(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
        let b = m(3, 2, &[1.0, 0.0, -1.0, 2.0, 0.5, 1.0]);
        let c = m(2, 2, &[2.0, 1.0, 1.0, 3.0]);
        assert_eq!(a.matmul(&b).unwrap(), a.matmul_ijk(&b).unwrap());
        let left = &(&a * &b) * &c;
        let right = &a * &(&b * &c);
        assert!(left.max_abs_diff(&right) < 1e-12);
    }

    #[test]
    fn shape_errors_are_reported() {
        let a = Matrix::zeros(2, 3);
        let b = Matrix::zeros(2, 3);
        let err = a.matmul(&b).unwrap_err();
        assert_eq!(err.to_string(), "cannot multiply: 2x3 with 2x3");
        assert!(a.matvec(&[1.0, 2.0]).is_err());
        assert!(Matrix::from_vec(2, 2, vec![1.0; 3]).is_err());
    }

    #[test]
    fn dot_and_norm() {
        assert_eq!(dot(&[3.0, 4.0], &[1.0, 2.0]), 11.0);
        assert_eq!(norm(&[3.0, 4.0]), 5.0);
        let a = m(2, 2, &[2.0, 1.0, 1.0, 3.0]);
        assert_eq!(a.matvec(&[1.0, 2.0]).unwrap(), vec![4.0, 7.0]);
    }
}
```

The benchmark in `src/main.rs` multiplies two 512×512 matrices filled by a tiny built-in random generator, so it needs no crates:

```rust
//! Times the two loop orders on a 512 x 512 product.
//! Run with: cargo run --release

use matrix::Matrix;
use std::time::Instant;

/// A tiny linear congruential generator, so the example needs no crates.
fn pseudo_random(rows: usize, cols: usize, seed: u64) -> Matrix {
    let mut state = seed;
    let data = (0..rows * cols)
        .map(|_| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((state >> 11) as f64 / (1u64 << 53) as f64) - 0.5
        })
        .collect();
    Matrix::from_vec(rows, cols, data).expect("length matches shape")
}

fn best_of<F: FnMut() -> Matrix>(runs: usize, mut f: F) -> (f64, Matrix) {
    let mut best = f64::INFINITY;
    let mut out = f();
    for _ in 0..runs {
        let t = Instant::now();
        out = f();
        best = best.min(t.elapsed().as_secs_f64());
    }
    (best, out)
}

fn main() {
    let n = 512;
    let a = pseudo_random(n, n, 1);
    let b = pseudo_random(n, n, 2);
    let flops = 2.0 * (n as f64).powi(3);

    let (t_ijk, c1) = best_of(3, || a.matmul_ijk(&b).unwrap());
    let (t_ikj, c2) = best_of(3, || a.matmul(&b).unwrap());
    println!("n = {n}, one thread, best of 3 runs");
    println!(
        "i-j-k order: {:7.1} ms  ({:.2} GFLOP/s)",
        t_ijk * 1e3,
        flops / t_ijk / 1e9
    );
    println!(
        "i-k-j order: {:7.1} ms  ({:.2} GFLOP/s)",
        t_ikj * 1e3,
        flops / t_ikj / 1e9
    );
    println!("speed-up from loop order alone: {:.1}x", t_ijk / t_ikj);
    println!(
        "max |difference| between results: {:.1e}",
        c1.max_abs_diff(&c2)
    );
    println!("checksum (sum of entries): {:.6}", c2.sum());
}
```

`cargo test` passes all five tests and `cargo clippy -- -D warnings` is clean. One run of `cargo run --release` printed:

```text
n = 512, one thread, best of 3 runs
i-j-k order:   356.4 ms  (0.75 GFLOP/s)
i-k-j order:    35.9 ms  (7.47 GFLOP/s)
speed-up from loop order alone: 9.9x
max |difference| between results: 0.0e0
checksum (sum of entries): 159.554191
```

Across four runs the two orders took 253 to 574 ms and 31 to 47 ms, speed-ups of 8 to 12. The results are bit-for-bit identical because each entry adds the same products in the same order of k; only the order in which entries are visited changed.

**Why the order matters.** In i-j-k order the innermost loop reads `other` down a column, jumping 512 entries (4 KB) between consecutive reads, so almost every read misses the processor's cache. In i-k-j order the innermost loop reads one row of `other` and updates one row of `c`, both contiguous, so the hardware prefetches them and the compiler turns the loop into vector instructions.

**Honest comparison.** NumPy's 512×512 product took about 3.9 ms on the same machine, about 70 GFLOP/s and roughly ten times faster than the better Rust loop, even when limited to one thread. Libraries such as OpenBLAS split the matrices into blocks that fit in cache and use hand-tuned kernels for the processor's vector registers. The lesson is not “write your own matrix multiply”. For real work in Rust, use a crate that does this: `ndarray` (with a BLAS backend), `nalgebra`, or `faer`. Rust earns its place in ML systems elsewhere, in streaming data, custom kernels and safe services, as later parts show.

## Summary

- A vector is a list of numbers and an arrow; a matrix is a table of numbers and a linear map. Column j of a matrix is where **e**ⱼ lands.
- The dot product measures alignment, **u**ᵀ**v** = ‖**u**‖‖**v**‖cos θ; cosine similarity compares direction only. Norms measure length: L2 for distances, L1 for sparsity, L∞ for worst cases.
- *A***x** is either dot products with rows or a combination of columns. *AB* means “B, then A”, so it is associative but not commutative, and transposes and inverses of products reverse the order.
- The determinant is the volume scaling factor; zero means the matrix crushes a dimension and has no inverse. Rank counts independent columns, and rank + nullity = number of columns.
- The best approximation leaves an error orthogonal to what you approximate with; that is the geometry of least squares.
- In code: keep shapes explicit, beware broadcasting, solve instead of inverting, vectorize, and remember that memory order can change speed several-fold.

## Cheat sheet

| Topic | Facts to keep at hand |
| --- | --- |
| Dot and norms | **u**ᵀ**v** = Σuᵢvᵢ · ‖**x**‖₂ = √(**x**ᵀ**x**) · cos θ = **u**ᵀ**v** / (‖**u**‖‖**v**‖) · \|**u**ᵀ**v**\| ≤ ‖**u**‖‖**v**‖ |
| Projection | projᵤ **v** = (**u**ᵀ**v** / **u**ᵀ**u**) **u** · P = X(XᵀX)⁻¹Xᵀ |
| Shapes | (m×n)(n×p) = m×p · cost m·n·p multiply-adds |
| Algebra | (AB)C = A(BC) · AB ≠ BA · (AB)ᵀ = BᵀAᵀ · (AB)⁻¹ = B⁻¹A⁻¹ |
| 2×2 | det \[\[a, b\], \[c, d\]\] = ad − bc · inverse = \[\[d, −b\], \[−c, a\]\] / (ad − bc) |
| Determinant | det(AB) = det A det B · det = 0 ⇔ singular · triangular: product of diagonal |
| Rank | column rank = row rank · rank + nullity = n |
| NumPy | `@` matrix product, `*` elementwise · `np.linalg.solve`, `lstsq`, `matrix_rank`, `norm` · never `inv(A) @ b` |

## Exercises

1. **L1.** A 64×64 colour photo has three numbers (red, green, blue) per pixel. How long is it as a vector?
2. **L2.** For **u** = (1, 2, 2) and **v** = (2, 0, 1), compute **u**ᵀ**v**, both L2 norms and the cosine similarity.
3. **L2.** With *A* = \[\[1, 2\], \[0, 1\]\] and *B* = \[\[1, 0\], \[3, 1\]\], compute *AB* and *BA* by hand.
4. **L2.** Invert \[\[4, 7\], \[2, 6\]\] with the 2×2 formula and check that the product with the original is *I*.
5. **L2.** Find the rank of \[\[1, 2\], \[2, 4\], \[3, 6\]\] and a vector spanning its null space. Check your answer against rank–nullity.
6. **L2.** A neural-network layer computes *XW* + **b** with *X* of shape (32, 784), *W* of shape (784, 128) and **b** of shape (128,). What is the output shape, and how many multiply-adds does *XW* take?
7. **L3.** Prove the parallelogram law ‖**x** + **y**‖² + ‖**x** − **y**‖² = 2‖**x**‖² + 2‖**y**‖².
8. **L3.** Show that *P* = *X*(*X*ᵀ*X*)⁻¹*X*ᵀ satisfies *P*² = *P* and *P*ᵀ = *P*. What is its rank when *X* is n×d with independent columns?
9. **L3.** For *X* of shape (5, 3), `X - X.mean(axis=0)` works but `X - X.mean(axis=1)` raises an error. Explain both using the broadcasting rule, and fix the second so it subtracts each row's mean.
10. **L3.** Add a `matmul_blocked` method to the Rust crate that multiplies 64×64 tiles at a time, and measure it against `matmul` for n = 512 and n = 1024. Does it help on your machine, and why?

**Answer sketches.** (1) 64 × 64 × 3 = 12,288. (2) **u**ᵀ**v** = 4, ‖**u**‖ = 3, ‖**v**‖ = √5 ≈ 2.236, cosine = 4 / 6.708 = 0.5963. (3) *AB* = \[\[7, 2\], \[3, 1\]\] and *BA* = \[\[1, 2\], \[3, 7\]\]. (4) det = 10, inverse = \[\[0.6, −0.7\], \[−0.2, 0.4\]\]. (5) Rank 1, since every row is a multiple of (1, 2); the null space is spanned by (2, −1), and 1 + 1 = 2 columns. (6) (32, 128), with 32 × 784 × 128 = 3,211,264 multiply-adds. (7) Expand both squares; the cross terms ±2**x**ᵀ**y** cancel. (8) *P*² = *X*(*X*ᵀ*X*)⁻¹(*X*ᵀ*X*)(*X*ᵀ*X*)⁻¹*X*ᵀ = *P*, and transposing reverses the factors of a symmetric product; the rank is d. (9) `X.mean(axis=0)` has shape (3,), which lines up with the trailing 3; `X.mean(axis=1)` has shape (5,), which does not match 3. Use `X - X.mean(axis=1, keepdims=True)`. (10) Blocking keeps a tile of each matrix in cache; the gain is usually small at n = 512, where the matrices nearly fit in cache, and larger at n = 1024 and beyond.

## Interview questions

**L2. What is the difference between `*` and `@` in NumPy or PyTorch?** `*` multiplies element by element (with broadcasting); `@` is the matrix product. For square matrices both run without error, so mixing them up produces wrong numbers silently.

**L2. Why use cosine similarity rather than Euclidean distance to compare text embeddings?** Cosine compares direction and ignores length, and length often reflects things like document size or word frequency rather than meaning. For unit-length vectors the two agree anyway: ‖**u** − **v**‖² = 2 − 2 cos θ, which is why many systems normalize embeddings and then use either.

**L3. Why should you not compute a matrix inverse to solve A x = b?** It costs about three times as much as an LU-based solve and is less accurate: `solve` is backward stable, while multiplying by a computed inverse can amplify rounding error, as the Hilbert example shows. Use `solve`, `lstsq` or a Cholesky factorization.

**L3. In linear regression, XᵀX turns out to be singular. What does that mean and what do you do?** Some feature is an exact linear combination of others (duplicated or one-hot columns with an intercept), or there are more features than examples. Remove the redundancy, add ridge regularization (*X*ᵀ*X* + λ*I* is always invertible for λ > 0), or use `lstsq` or the pseudo-inverse to get the minimum-norm solution.

**L3. A is 1000×10, B is 10×1000 and C is 1000×1. Is (AB)C or A(BC) faster?** (*AB*)*C* costs 1000·10·1000 + 1000·1000·1 = 11 million multiply-adds and builds a 1000×1000 intermediate; *A*(*BC*) costs 10·1000·1 + 1000·10·1 = 20,000. Associativity lets you choose, and the choice matters a factor of 550 here. Automatic differentiation faces the same choice (chapter [1.6](06-automatic-differentiation.md)).

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | [3Blue1Brown, *Essence of Linear Algebra*](https://www.3blue1brown.com/topics/linear-algebra) | Short animated lessons that build the “matrix as a map” picture |
| L2 | Gilbert Strang, [*Introduction to Linear Algebra*](https://math.mit.edu/~gs/linearalgebra/) (6th edition, 2023) | The classic first course, organized around the four fundamental subspaces |
| L2 | Deisenroth, Faisal and Ong, [*Mathematics for Machine Learning*](https://mml-book.github.io/), chapters 2–3 | Vectors, matrices, norms and projections with ML examples; free PDF |
| L3 | Trefethen and Bau, *Numerical Linear Algebra* (SIAM, 1997), lectures 1–5 and 20–22 | How solvers really work, and why stability matters |
| L3 | Goto and van de Geijn, [“Anatomy of high-performance matrix multiplication”](https://doi.org/10.1145/1356052.1356053), *ACM Transactions on Mathematical Software* (2008) | Why BLAS is ten times faster than a good loop |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.1 Math warm-up](01-math-warm-up.md) · [1.3 Linear algebra in depth →](03-linear-algebra-in-depth.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
