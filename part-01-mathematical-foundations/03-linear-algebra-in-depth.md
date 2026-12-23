# 1.3 Linear algebra in depth

[Contents](../README.md) · [Part I](README.md) · [← 1.2 Vectors and matrices](02-vectors-and-matrices.md) · [1.4 Calculus →](04-calculus.md) · [Code](code/)

A matrix is easiest to understand through the directions it treats specially: eigenvectors, which it only stretches, and singular vectors, which turn the whole map into a rotation, a stretch and another rotation. These two ideas give PCA, low-rank compression, the stability of linear systems, the convergence speed of optimizers and the behaviour of Markov chains and PageRank. This chapter builds them from the definitions to the randomized algorithms that run them on millions of rows, and to the random-matrix theory that tells you which patterns in your data are real.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | Big idea through Python | Compute and interpret eigenvalues, the SVD and PCA; choose how many components to keep; build a low-rank approximation |
| L3 | + Derivations, in practice | Prove the spectral theorem and Eckart–Young in outline; derive PCA as variance maximization; pick the right library routine and avoid sign, scaling and conditioning traps |
| L4 | + Rust, theory, at scale | Implement power iteration with deflation; state Courant–Fischer, Weyl and Davis–Kahan and use them to reason about stability; run randomized SVD and Lanczos on large data |
| L5 | + Architecture and trade-offs | Decide between exact, truncated, randomized and streaming decompositions in a system; recognize low-rank structure in recommenders, embeddings and model fine-tuning |
| L6 | + Frontier | Use the Marchenko–Pastur law to separate signal from noise; follow current work on sketching and on the spectra of trained networks |

Prerequisites: chapter [1.2](02-vectors-and-matrices.md). A math graduate can read the Formal layers as a recap and start at the L3 layer.

## [L2] The big idea: every matrix has special directions

Chapter [1.2](02-vectors-and-matrices.md) showed that a matrix moves every arrow in the plane. Most arrows change direction when moved. A few do not: the matrix only stretches or shrinks them. Those are the *eigenvectors*, and the stretch factors are the *eigenvalues*. If you know them, you know the matrix, because any arrow can be split into eigenvector pieces that each just get scaled.

For a cloud of data points, the eigenvectors of the covariance matrix point along the directions in which the data spread out most. Keeping only the top few directions is *principal component analysis* (PCA), the oldest and still the most used way to compress data and see its structure: the 64 pixel values of a handwritten digit carry 90% of their variation in just 21 directions.

Not every matrix has a full set of real eigenvectors, and rectangular matrices have none at all. The *singular value decomposition* (SVD) fixes that. It says that every matrix, of any shape, is a rotation, then a stretch along the axes, then another rotation. The stretch factors, the *singular values*, measure how much the matrix can amplify anything, how close it is to losing a dimension, and how well it can be compressed. Almost every topic in this chapter is one of these two decompositions seen from a different side.

## [L2] Eigenvalues and eigenvectors

A nonzero vector **v** is an *eigenvector* of a square matrix *A*, with *eigenvalue* λ, when

```math
A\mathbf{v} = \lambda \mathbf{v}
```

*A* sends **v** to a multiple of itself. Any nonzero multiple of an eigenvector is also one, so eigenvectors are usually reported with length 1, and their sign is arbitrary.

### Finding them by hand

*A***v** = λ**v** means (*A* − λ*I*)**v** = **0** with **v** ≠ **0**, so *A* − λ*I* must be singular: det(*A* − λ*I*) = 0. That equation, the *characteristic polynomial*, has degree n, so an n×n matrix has n eigenvalues counted with multiplicity, possibly complex.

For *A* = \[\[2, 1\], \[1, 2\]\]: det(*A* − λ*I*) = (2 − λ)² − 1 = 0, so λ = 3 or λ = 1. For λ = 3, (*A* − 3*I*)**v** = **0** gives **v** = (1, 1)/√2; for λ = 1 it gives (1, −1)/√2. The matrix stretches the diagonal direction by 3 and leaves the anti-diagonal alone. Two checks hold for every matrix: the *trace* (sum of the diagonal) equals the sum of the eigenvalues, 4 = 3 + 1, and the determinant equals their product, 3 = 3 × 1.

By hand is only for 2×2 and 3×3 cases. Polynomials of degree five and above have no general formula for their roots, so real software never uses the characteristic polynomial; it uses iterative algorithms (the QR algorithm, Lanczos, power iteration) covered below.

### Diagonalization and powers

If an n×n matrix has n independent eigenvectors, put them as the columns of *V* and the eigenvalues on the diagonal of Λ. Then *AV* = *V*Λ, so

```math
A = V \Lambda V^{-1}, \qquad A^{k} = V \Lambda^{k} V^{-1}
```

Powers become easy: for our *A*, *A*¹⁰ has entries (3¹⁰ ± 1)/2, that is 29,525 on the diagonal and 29,524 off it, which the Python layer confirms. More important is what this says about repetition. Applying a matrix many times multiplies each eigenvector component by λᵏ, so the component with the largest |λ| takes over and the rest fade. That single fact explains why repeated multiplication can explode (|λ| > 1) or vanish (|λ| < 1), the original gradient problem of recurrent networks, and why power iteration finds the top eigenvector.

### When things are less tidy

- **Complex eigenvalues.** A 90-degree rotation \[\[0, −1\], \[1, 0\]\] moves every real arrow off its line, and its eigenvalues are ±i. Complex eigenvalues signal rotation.
- **Too few eigenvectors.** The shear \[\[1, 1\], \[0, 1\]\] has the eigenvalue 1 twice but only one eigenvector direction, (1, 0). Such *defective* matrices cannot be diagonalized; the SVD below still works.
- **Symmetric matrices** have none of these problems, which is why the next section gives them their own theorem.

### A Markov chain

Three states, with column j of *P* holding the probabilities of moving from state j to each state:

```math
P = \begin{bmatrix} 0.9 & 0.2 & 0.1 \\ 0.05 & 0.7 & 0.3 \\ 0.05 & 0.1 & 0.6 \end{bmatrix}
```

If **p** is today's probability of being in each state, tomorrow's is *P***p**. A distribution that does not change, *P***π** = **π**, is an eigenvector with eigenvalue 1, and here it is **π** = (0.6207, 0.2414, 0.1379). The other eigenvalues are 0.7225 and 0.4775, so any starting distribution approaches **π** with its error shrinking by roughly a factor 0.7225 per step; after 50 steps, starting surely in state 1 gives **π** to four decimals. Google's original PageRank is this computation with the web's link graph as *P*, and the second eigenvalue sets how many iterations it needs.

## [L2] Symmetric matrices, the spectral theorem, positive definiteness

### The spectral theorem

If *A* is real and symmetric (*A* = *A*ᵀ), then all its eigenvalues are real, its eigenvectors can be chosen orthonormal, and

```math
A = Q \Lambda Q^\top = \sum_{i=1}^{n} \lambda_i \, \mathbf{q}_i \mathbf{q}_i^\top, \qquad Q^\top Q = I
```

In words: a symmetric matrix is a stretch along n perpendicular axes, by factor λᵢ along axis **q**ᵢ. The sum on the right writes it as n rank-one pieces, one per axis, which is the form PCA and low-rank approximation use. The Python layer checks the theorem on a random symmetric 5×5 matrix: *Q*ᵀ*Q* = *I* and *Q*Λ*Q*ᵀ = *A* to rounding error. The proof is in the L3 layer.

Symmetric matrices are everywhere in ML, which is why this theorem matters so much:

| Symmetric matrix | Where it appears |
| --- | --- |
| Covariance matrix | PCA, Gaussian models, whitening (chapter [1.7](07-probability.md) and Part XII) |
| *X*ᵀ*X* | Least squares and ridge regression (chapters [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md), [12.2](../part-12-classical-machine-learning/02-regularization/README.md)) |
| Hessian of a loss | Curvature, Newton's method, sharpness of minima (chapter [1.9](09-optimization.md)) |
| Kernel or Gram matrix | Support vector machines, Gaussian processes, attention scores before the softmax when queries and keys share weights |
| Graph Laplacian | Spectral clustering, graph neural networks |

### Quadratic forms and their shape

A symmetric matrix defines a *quadratic form* *f*(**x**) = **x**ᵀ*A***x**. In the eigenvector coordinates **y** = *Q*ᵀ**x** it becomes Σ λᵢ yᵢ², a sum of squares with weights λᵢ. So the level set **x**ᵀ*A***x** = 1 of a matrix with positive eigenvalues is an ellipse (in higher dimensions, an ellipsoid) whose axes point along the eigenvectors and have half-lengths 1/√λᵢ. A loss surface near its minimum looks like such a bowl, and chapter [1.9](09-optimization.md) shows that gradient descent zig-zags when the bowl is long and thin, that is when λₘₐₓ/λₘᵢₙ is large.

The *Rayleigh quotient* **x**ᵀ*A***x** / **x**ᵀ**x** always lies between the smallest and largest eigenvalue, and reaches them at the corresponding eigenvectors. PCA is exactly the search for the direction that maximizes it.

### Positive definite and semidefinite

A symmetric matrix is *positive definite* if **x**ᵀ*A***x** > 0 for every **x** ≠ **0**, and *positive semidefinite* (PSD) if **x**ᵀ*A***x** ≥ 0. Three equivalent tests:

- all eigenvalues are positive (or, for PSD, nonnegative);
- *A* = *B*ᵀ*B* for some matrix *B* (independent columns for the strict case);
- for the strict case, a Cholesky factorization *A* = *LL*ᵀ with *L* lower triangular succeeds.

Every Gram matrix *M*ᵀ*M* is PSD, because **x**ᵀ*M*ᵀ*M***x** = ‖*M***x**‖² ≥ 0; the Python layer shows a random one with eigenvalues from 0.112 to 8.079, all positive. Covariance matrices are Gram matrices of centred data, so they are PSD too. When software reports a covariance or kernel matrix with a slightly negative eigenvalue such as −10⁻¹⁴, that is rounding error, and the usual fix is to add a tiny multiple of *I* (called *jitter*) before a Cholesky factorization.

## [L2] The singular value decomposition

Every real m×n matrix, square or not, symmetric or not, can be written as

```math
A = U \Sigma V^\top = \sum_{i=1}^{r} \sigma_i \, \mathbf{u}_i \mathbf{v}_i^\top
```

where *U* (m×m) and *V* (n×n) are orthogonal, Σ (m×n) is zero except for the *singular values* σ₁ ≥ σ₂ ≥ … ≥ 0 on its diagonal, and r is the rank, the number of nonzero singular values. The columns **u**ᵢ and **v**ᵢ are the left and right *singular vectors*. In code you almost always want the *thin* SVD, which keeps only the first min(m, n) columns of *U* and *V*: `np.linalg.svd(A, full_matrices=False)`.

### What it says geometrically

Read right to left, *U*Σ*V*ᵀ**x** rotates **x** (multiply by *V*ᵀ), stretches each axis by σᵢ, then rotates again (multiply by *U*). Equivalently, *A***v**ᵢ = σᵢ**u**ᵢ: the right singular vectors are perpendicular input directions that come out perpendicular, stretched by σᵢ. So the unit circle always maps to an ellipse whose half-axes are the singular values.

![B maps the unit circle to an ellipse with half-axes σ₁ = 6.71 and σ₂ = 2.24. Computed in ch1_3_linear_algebra.py · 49 points on the circle; signs of the singular vectors chosen to point up and right](images/03-1-b-maps-the-unit-circle-to.png)

*Computed in ch1\_3\_linear\_algebra.py · 49 points on the circle; signs of the singular vectors chosen to point up and right*

For *B* = \[\[3, 0\], \[4, 5\]\], the input direction (0.71, 0.71) is stretched most, by σ₁ = 6.7082 = √45, and the perpendicular direction (0.71, −0.71) least, by σ₂ = 2.2361 = √5. *B* is not symmetric, so its eigenvectors would not be perpendicular; the singular vectors always are.

### How it connects to eigenvalues

*A*ᵀ*A* = *V*ΣᵀΣ*V*ᵀ and *AA*ᵀ = *U*ΣΣᵀ*U*ᵀ. Both are symmetric PSD matrices, and these are their spectral decompositions. So the right singular vectors are the eigenvectors of *A*ᵀ*A*, the left ones are the eigenvectors of *AA*ᵀ, and σᵢ² are the eigenvalues of either: for *B*, *B*ᵀ*B* has eigenvalues 45 and 5. For a symmetric PSD matrix the SVD and the eigendecomposition coincide.

### What the singular values tell you

| Quantity | In terms of singular values | For *B* |
| --- | --- | --- |
| Rank | number of nonzero σᵢ | 2 |
| Largest stretch of any unit vector, ‖*A*‖₂ | σ₁ | 6.7082 |
| Smallest stretch (square, full-rank case) | σₙ | 2.2361 |
| Condition number κ(*A*) | σ₁ / σₙ | 3.0 |
| \|det *A*\| (square case) | product of the σᵢ | 15 |
| Frobenius norm ‖*A*‖\_F | √(Σ σᵢ²) | √50 = 7.0711 |

The condition number measures how much the matrix can amplify relative errors when you solve with it: about 3 for *B*, but 1.6 × 10¹⁶ for the 12×12 Hilbert matrix in chapter [1.2](02-vectors-and-matrices.md), which is why no method could recover that solution. Real data use a *numerical rank*: singular values below a tolerance such as σ₁ × max(m, n) × machine epsilon count as zero, which is what `np.linalg.matrix_rank` does.

### The pseudo-inverse

Inverting the nonzero singular values gives the *Moore–Penrose pseudo-inverse*, defined for every matrix:

```math
A^{+} = V \Sigma^{+} U^\top, \qquad \Sigma^{+} \text{ has } 1/\sigma_i \text{ where } \sigma_i \gt 0 \text{ and } 0 \text{ elsewhere}
```

**x** = *A*⁺**b** is the least-squares solution of *A***x** = **b**, and among all least-squares solutions it is the one with the smallest norm. For the single equation x₁ + x₂ + x₃ = 3 it returns (1, 1, 1), with norm 1.7321; the equally valid solution (3, 0, 0) has norm 3. This minimum-norm choice is what gradient descent started from zero converges to in overparameterized linear models, the link to double descent in chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md).

## [L2] PCA on real handwritten digits

*Principal component analysis* finds the directions along which a dataset varies most, ranks them, and lets you keep only the top few. It is used to compress data, to visualize it in two or three dimensions, to remove noise, and to decorrelate features before another model.

### The recipe

1. Start from the data matrix *X* (n examples, d features) and *centre* it: subtract each column's mean, giving *X*ᶜ.
2. Form the covariance matrix *S* = *X*ᶜᵀ*X*ᶜ / (n − 1), a d×d symmetric PSD matrix.
3. Take its eigendecomposition *S* = *V*Λ*V*ᵀ with eigenvalues sorted from largest to smallest. Column **v**ᵢ is the i-th *principal direction* (also called a loading vector) and λᵢ is the variance of the data along it.
4. Keep the first k directions. The *scores*, the new k-dimensional coordinates of each example, are *Z* = *X*ᶜ*V*ₖ, and *ZV*ₖᵀ plus the mean is the best k-dimensional reconstruction.

In practice step 2 is skipped: take the thin SVD *X*ᶜ = *U*Σ*V*ᵀ directly. Then *S* = *V*(Σ²/(n − 1))*V*ᵀ, so the principal directions are the right singular vectors, the variances are σᵢ²/(n − 1), and the scores are *U*ₖΣₖ. Working on *X*ᶜ rather than *S* avoids squaring the condition number, the same issue as forming *X*ᵀ*X* in least squares.

The *explained variance ratio* of component i is λᵢ / Σⱼ λⱼ, the share of the total variation it captures.

### What it finds in the digits data

scikit-learn ships a dataset of 1,797 handwritten digits, each an 8×8 grey image flattened to 64 pixel values from 0 to 16. After centring, the data matrix has rank 61, not 64, because three pixels on the image border are 0 in every image and centring turns those columns into zeros. The first five components explain 14.89%, 13.62%, 11.79%, 8.41% and 5.78% of the variance.

![21 of 64 directions carry 90% of the variation in handwritten digits. scikit-learn digits dataset (1,797 × 64), computed in ch1_3_linear_algebra.py](images/03-2-21-of-64-directions-carry-90.png)

*scikit-learn digits dataset (1,797 × 64), computed in ch1\_3\_linear\_algebra.py*

The curve rises steeply and then flattens: 5 components already explain half the variance, 13 explain 80%, and 41 explain 99%. The last few components explain essentially nothing; that is the rank deficit showing up. Our hand-rolled SVD matches scikit-learn's `PCA` to rounding error.

### Choosing k, and what PCA cannot do

Three common rules pick k: a variance threshold (90% or 95% is typical), an *elbow* where the curve flattens, or, best when there is a downstream task, cross-validating that task's accuracy for several k. Before running PCA, standardize the columns if they are measured in different units, otherwise the feature with the largest numbers dominates; the digit pixels share one scale, so here centring alone is right.

PCA has real limits. It finds linear directions only, so curved structure needs kernel PCA, autoencoders or methods such as UMAP (Part XIV). It maximizes variance, which is not the same as separating classes; linear discriminant analysis does that. It is sensitive to outliers, because squared distances let one extreme point pull a direction towards it. And each component mixes all features, which makes components hard to interpret; sparse PCA trades some variance for readable components.

## [L2] Low-rank approximation and matrix norms

### Measuring the size of a matrix

To say one matrix approximates another well, you need a norm for matrices. Three matter most, and all three are functions of the singular values:

| Norm | Definition | In singular values | Typical use |
| --- | --- | --- | --- |
| Frobenius ‖*A*‖\_F | √(Σᵢⱼ *A*ᵢⱼ²), the L2 norm of all entries | √(Σ σᵢ²) | Reconstruction error, weight decay on matrices |
| Spectral ‖*A*‖₂ | largest ‖*A***x**‖ over unit **x** | σ₁ | Worst-case amplification, Lipschitz constants, spectral normalization of GAN discriminators |
| Nuclear ‖*A*‖\_\* | sum of singular values | Σ σᵢ | A convex stand-in for rank, used in matrix completion |

The spectral norm is an *operator norm*: it measures what the matrix does to vectors, and so ‖*AB*‖₂ ≤ ‖*A*‖₂‖*B*‖₂. Stacking layers multiplies these bounds, which is how deep networks can amplify small input changes enormously.

### The best rank-k approximation

Cut the SVD sum after k terms:

```math
A_k = \sum_{i=1}^{k} \sigma_i \, \mathbf{u}_i \mathbf{v}_i^\top
```

The *Eckart–Young–Mirsky theorem* says no matrix of rank k is closer to *A*, in either the spectral or the Frobenius norm, and the errors are exactly what was thrown away:

```math
\|A - A_k\|_2 = \sigma_{k+1}, \qquad \|A - A_k\|_F^2 = \sum_{i \gt k} \sigma_i^2
```

The Python layer checks the Frobenius version on the centred digits data:

| Rank k | ‖*X*ᶜ − *X*ₖ‖\_F² | Sum of discarded σᵢ² |
| --- | --- | --- |
| 2 | 1,543,523.8 | 1,543,523.8 |
| 10 | 565,183.4 | 565,183.4 |
| 21 | 209,000.0 | 209,000.0 |
| 40 | 25,471.0 | 25,471.0 |

PCA with k components is precisely this approximation applied to centred data, which is why the variance curve above doubles as a compression curve.

### Why low rank is worth so much

A rank-k approximation of an m×n matrix is stored as two thin factors, k(m + n + 1) numbers instead of mn. For the digits matrix, 1,797 × 64 = 115,008 numbers shrink to 21 × (1,797 + 64 + 1) = 39,102 at rank 21, 34% of the original, while keeping 90% of the variance. Multiplying by the factored form also costs k(m + n) operations instead of mn.

Much of applied ML is a bet that some matrix is close to low rank: user–item ratings in recommender systems (users have a few tastes), word co-occurrence statistics behind classic word embeddings, and the weight updates made when fine-tuning a large model, which is the premise of LoRA (the L5 layer). When the bet holds, the truncated SVD or a factorization trained directly gives compression, denoising and generalization at once.

## [L2] Python

One script computes every number in this chapter, from the 2×2 examples to PCA on the digits, randomized SVD, the Davis–Kahan and Marchenko–Pastur demonstrations used in the deeper layers, and a cross-check of the Rust code. Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1 and scikit-learn 1.10.0; it runs in about 5 seconds on the test machine (2-core Xeon at 2.1 GHz).

Two NumPy habits to note. Use `np.linalg.eigh` (and `eigvalsh`) for symmetric matrices: it is faster, guarantees real output and orthonormal eigenvectors, and returns eigenvalues in *ascending* order, which is why the script reverses them. Use `np.linalg.eig` only for general matrices, and expect complex numbers.

```python
"""Chapter 1.3 Linear algebra in depth: eigenvalues, SVD, PCA, low rank, randomized SVD.

Run:  python3 ch1_3_linear_algebra.py
Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0.
"""
import time

import numpy as np
from scipy.integrate import quad
from scipy.sparse.linalg import LinearOperator, eigsh
from sklearn.datasets import load_digits
from sklearn.decomposition import PCA
from sklearn.utils.extmath import randomized_svd

np.set_printoptions(precision=4, suppress=True)
rng = np.random.default_rng(0)

# --- 1. Eigenvalues and eigenvectors ----------------------------------------
A = np.array([[2.0, 1.0], [1.0, 2.0]])
lam, V = np.linalg.eigh(A)                     # eigh: for symmetric matrices, ascending order
print("eigenvalues of [[2,1],[1,2]]:", lam)
print("eigenvectors (columns):\n", V)
print("trace =", np.trace(A), "= sum of eigenvalues", lam.sum(),
      "| det =", round(np.linalg.det(A), 6), "= product", lam.prod())
A10 = V @ np.diag(lam**10) @ V.T               # powers through the eigendecomposition
print("A^10 via eigenvalues:\n", A10, "\nmatches matrix_power:", np.allclose(A10, np.linalg.matrix_power(A, 10)))

R = np.array([[0.0, -1.0], [1.0, 0.0]])        # 90-degree rotation: no real eigenvectors
print("eigenvalues of a rotation:", np.linalg.eigvals(R))

# A Markov chain: column j holds the probabilities of moving from state j.
P = np.array([[0.9, 0.2, 0.1],
              [0.05, 0.7, 0.3],
              [0.05, 0.1, 0.6]])
w, U = np.linalg.eig(P)
k = np.argmin(np.abs(w - 1.0))
pi = np.real(U[:, k] / U[:, k].sum())
print("\nMarkov chain eigenvalues:", np.round(np.real(w), 4), "| stationary distribution:", pi)
print("P @ pi == pi:", np.allclose(P @ pi, pi), "| P^50 @ (1,0,0) =", np.linalg.matrix_power(P, 50) @ [1, 0, 0])

# --- 2. Symmetric matrices: the spectral theorem ------------------------------
M = rng.normal(size=(5, 5))
S = M + M.T
lam_s, Q = np.linalg.eigh(S)
print("\nsymmetric 5x5: Q^T Q = I:", np.allclose(Q.T @ Q, np.eye(5)),
      "| Q diag(lam) Q^T = S:", np.allclose(Q @ np.diag(lam_s) @ Q.T, S))
C = M.T @ M                                       # a Gram matrix is positive semidefinite
print("eigenvalues of M^T M (all >= 0):", np.linalg.eigvalsh(C))

# --- 3. The singular value decomposition -------------------------------------
B = np.array([[3.0, 0.0], [4.0, 5.0]])
Ub, sb, Vtb = np.linalg.svd(B)
print("\nSVD of [[3,0],[4,5]]: singular values", sb, "| squares", sb**2,
      "| eigenvalues of B^T B", np.linalg.eigvalsh(B.T @ B)[::-1])
print("U =\n", Ub, "\nV^T =\n", Vtb, "\nU S V^T = B:", np.allclose(Ub @ np.diag(sb) @ Vtb, B))
print("condition number sigma_max / sigma_min =", round(sb[0] / sb[1], 4), "=", round(np.linalg.cond(B), 4))

# Unit circle -> ellipse, for the chapter's drawing.
theta = np.linspace(0, 2 * np.pi, 49)
circle = np.vstack([np.cos(theta), np.sin(theta)])
ellipse = B @ circle
print("ellipse half-axes = singular values:", np.round(np.linalg.norm(ellipse, axis=0).max(), 4),
      np.round(np.linalg.norm(ellipse, axis=0).min(), 4), "(sampled on 49 points)")

# Pseudo-inverse: the minimum-norm solution of an underdetermined system.
Aw = np.array([[1.0, 1.0, 1.0]])               # one equation, three unknowns: x1 + x2 + x3 = 3
bw = np.array([3.0])
x_min = np.linalg.pinv(Aw) @ bw
print("\nmin-norm solution of x1+x2+x3=3:", x_min, "norm", round(np.linalg.norm(x_min), 4),
      "| another solution (3,0,0) has norm 3.0")

# --- 4. PCA on real data: 1,797 handwritten digits, 64 pixels each -----------
X = load_digits().data                          # shape (1797, 64), pixel values 0..16
Xc = X - X.mean(axis=0)
Ux, sx, Vtx = np.linalg.svd(Xc, full_matrices=False)
var = sx**2 / (X.shape[0] - 1)                  # variance along each principal direction
ratio = var / var.sum()
cum = np.cumsum(ratio)
print(f"\ndigits: shape {X.shape}, rank of centred data {np.linalg.matrix_rank(Xc)}")
print("variance explained by the first 5 components:", np.round(ratio[:5], 4))
for target in (0.5, 0.8, 0.9, 0.95, 0.99):
    print(f"  components needed for {target:.0%}: {np.searchsorted(cum, target) + 1}")
pca = PCA(n_components=10, svd_solver="full").fit(X)
print("matches scikit-learn PCA:", np.allclose(pca.explained_variance_ratio_, ratio[:10]))

# Eckart-Young: the rank-k truncation error equals the discarded singular values.
for kk in (2, 10, 21, 40):
    Xk = (Ux[:, :kk] * sx[:kk]) @ Vtx[:kk]
    err = np.linalg.norm(Xc - Xk) ** 2
    print(f"  rank {kk:2d}: ||X - X_k||_F^2 = {err:12.1f}, sum of discarded sigma^2 = {np.sum(sx[kk:]**2):12.1f}")
print("cumulative ratio rows for the chart:", ", ".join(f"{c:.4f}" for c in cum))
np.savetxt("digits_cov.csv", Xc.T @ Xc / (X.shape[0] - 1), delimiter=",")   # read by the Rust example

# --- 5. Power iteration for the top eigenvector --------------------------------
Cov = Xc.T @ Xc / (X.shape[0] - 1)
evals, evecs = np.linalg.eigh(Cov)
evals, top = evals[::-1], evecs[:, -1]
v = rng.normal(size=64)
v /= np.linalg.norm(v)
first_exact = None
print()
for it in range(1, 201):
    v = Cov @ v
    v /= np.linalg.norm(v)
    lam_est = v @ Cov @ v
    if first_exact is None and abs(lam_est - evals[0]) < 1e-6 * evals[0]:
        first_exact = it
    if it in (10, 50, 100, 200):
        ang = np.degrees(np.arccos(min(1.0, abs(v @ top))))
        print(f"power iteration step {it:3d}: lambda = {lam_est:.6f}, angle to true eigenvector {ang:.2e} degrees")
print(f"eigh gives {evals[0]:.6f}; lambda correct to 1e-6 (relative) from step {first_exact}; "
      f"ratio lambda2/lambda1 = {evals[1] / evals[0]:.4f}")

# --- 6. Randomized SVD versus full SVD on a large low-rank matrix ------------


def rsvd(Amat, k, oversample=10, power_iters=2, seed=0):
    """Halko-Martinsson-Tropp randomized SVD: sketch, orthonormalize, then a small exact SVD."""
    g = np.random.default_rng(seed)
    Om = g.normal(size=(Amat.shape[1], k + oversample))
    Yk = Amat @ Om
    for _ in range(power_iters):             # power iterations sharpen a slowly decaying spectrum
        Yk = Amat @ (Amat.T @ np.linalg.qr(Yk)[0])
    Qk = np.linalg.qr(Yk)[0]
    Ub_small, s_k, Vt_k = np.linalg.svd(Qk.T @ Amat, full_matrices=False)
    return (Qk @ Ub_small)[:, :k], s_k[:k], Vt_k[:k]


m, n_, r = 4000, 2000, 20
L = rng.normal(size=(m, r)) @ np.diag(np.linspace(100, 10, r)) @ rng.normal(size=(r, n_)) / np.sqrt(n_)
Big = L + 0.1 * rng.normal(size=(m, n_))
t0 = time.perf_counter()
s_full = np.linalg.svd(Big, compute_uv=False)
t_full = time.perf_counter() - t0
t0 = time.perf_counter()
_, s_rand, _ = rsvd(Big, 10)
t_rand = time.perf_counter() - t0
t0 = time.perf_counter()
_, s_skl, _ = randomized_svd(Big, 10, random_state=0)
t_skl = time.perf_counter() - t0
print(f"\n{m}x{n_} rank-{r} plus noise: full SVD {t_full:.2f} s, our randomized SVD {t_rand:.3f} s, "
      f"scikit-learn {t_skl:.3f} s")
print("top 5 singular values, full:", np.round(s_full[:5], 4))
print("top 5 singular values, ours:", np.round(s_rand[:5], 4))
print("largest relative error in top 10:", f"{np.max(np.abs(s_rand - s_full[:10]) / s_full[:10]):.1e}")

# --- 7. Small eigengap, unstable eigenvectors (Davis-Kahan in action) --------
for gap in (1.0, 1e-3):
    D = np.diag([1.0 + gap, 1.0])
    E = 1e-4 * np.array([[0.0, 1.0], [1.0, 0.0]])
    _, Vd = np.linalg.eigh(D + E)
    angle = np.degrees(np.arccos(abs(Vd[:, 1] @ [1.0, 0.0])))
    print(f"gap {gap:g}: a perturbation of size 1e-4 turns the top eigenvector by {angle:.4f} degrees")

# --- 8. Marchenko-Pastur: eigenvalues of pure-noise covariance ----------------
n_s, d = 2000, 500
Z = rng.normal(size=(n_s, d))
ev = np.linalg.eigvalsh(Z.T @ Z / n_s)
gamma = d / n_s
print(f"\nnoise only, n={n_s}, d={d}: true covariance is I (all eigenvalues 1)")
print(f"sample eigenvalues range [{ev.min():.4f}, {ev.max():.4f}]; "
      f"Marchenko-Pastur edges [{(1 - gamma**0.5)**2:.4f}, {(1 + gamma**0.5)**2:.4f}]")
counts, edges = np.histogram(ev, bins=20, range=(0.0, 2.5))
print("histogram counts:", counts.tolist())
lo_e, hi_e = (1 - gamma**0.5) ** 2, (1 + gamma**0.5) ** 2


def mp_density(x):
    return np.sqrt(max((hi_e - x) * (x - lo_e), 0.0)) / (2 * np.pi * gamma * x)


expected = [d * quad(mp_density, max(a_, lo_e), min(b_, hi_e))[0] if b_ > lo_e and a_ < hi_e else 0.0
            for a_, b_ in zip(edges[:-1], edges[1:])]
print("Marchenko-Pastur expected counts:", [round(e, 1) for e in expected])

# --- 9. Cross-check the Rust example and compare with Lanczos (ARPACK) --------
state, mask, vals = 42, (1 << 64) - 1, []
for _ in range(1000 * 100):              # the same generator as the Rust code
    state = (state * 6364136223846793005 + 1442695040888963407) & mask
    vals.append((state >> 11) / float(1 << 53) - 0.5)
G = np.array(vals).reshape(1000, 100)
gram = G @ G.T
print("\nRust example cross-check, top 3 eigenvalues of G G^T:", np.round(np.linalg.eigvalsh(G.T @ G)[::-1][:3], 4))
t0 = time.perf_counter()
np.linalg.eigvalsh(gram)
t_full = time.perf_counter() - t0
count = {"n": 0}


def matvec(x):
    count["n"] += 1
    return gram @ x


op = LinearOperator(gram.shape, matvec=matvec, dtype=float)
t0 = time.perf_counter()
top3 = eigsh(op, k=3, which="LA", tol=1e-8, return_eigenvectors=False)
t_lanczos = time.perf_counter() - t0
print(f"full eigvalsh {t_full * 1e3:.0f} ms; Lanczos (eigsh) top 3 {np.round(np.sort(top3)[::-1], 4)} "
      f"in {t_lanczos * 1e3:.0f} ms using {count['n']} matrix-vector products")
```

Output (the long list of 64 cumulative ratios, which feeds the chart above, is shortened here):

```text
eigenvalues of [[2,1],[1,2]]: [1. 3.]
eigenvectors (columns):
 [[-0.7071  0.7071]
 [ 0.7071  0.7071]]
trace = 4.0 = sum of eigenvalues 4.0 | det = 3.0 = product 3.0
A^10 via eigenvalues:
 [[29525. 29524.]
 [29524. 29525.]] 
matches matrix_power: True
eigenvalues of a rotation: [0.+1.j 0.-1.j]

Markov chain eigenvalues: [1.     0.7225 0.4775] | stationary distribution: [0.6207 0.2414 0.1379]
P @ pi == pi: True | P^50 @ (1,0,0) = [0.6207 0.2414 0.1379]

symmetric 5x5: Q^T Q = I: True | Q diag(lam) Q^T = S: True
eigenvalues of M^T M (all >= 0): [0.112  0.2429 3.3676 6.6151 8.0793]

SVD of [[3,0],[4,5]]: singular values [6.7082 2.2361] | squares [45.  5.] | eigenvalues of B^T B [45.  5.]
U =
 [[-0.3162 -0.9487]
 [-0.9487  0.3162]] 
V^T =
 [[-0.7071 -0.7071]
 [-0.7071  0.7071]] 
U S V^T = B: True
condition number sigma_max / sigma_min = 3.0 = 3.0
ellipse half-axes = singular values: 6.7082 2.2361 (sampled on 49 points)

min-norm solution of x1+x2+x3=3: [1. 1. 1.] norm 1.7321 | another solution (3,0,0) has norm 3.0

digits: shape (1797, 64), rank of centred data 61
variance explained by the first 5 components: [0.1489 0.1362 0.1179 0.0841 0.0578]
  components needed for 50%: 5
  components needed for 80%: 13
  components needed for 90%: 21
  components needed for 95%: 29
  components needed for 99%: 41
matches scikit-learn PCA: True
  rank  2: ||X - X_k||_F^2 =    1543523.8, sum of discarded sigma^2 =    1543523.8
  rank 10: ||X - X_k||_F^2 =     565183.4, sum of discarded sigma^2 =     565183.4
  rank 21: ||X - X_k||_F^2 =     209000.0, sum of discarded sigma^2 =     209000.0
  rank 40: ||X - X_k||_F^2 =      25471.0, sum of discarded sigma^2 =      25471.0
cumulative ratio rows for the chart: 0.1489, 0.2851, 0.4030, 0.4871, 0.5450, ..., 1.0000

power iteration step  10: lambda = 168.086447, angle to true eigenvector 5.75e+01 degrees
power iteration step  50: lambda = 178.977188, angle to true eigenvector 2.53e+00 degrees
power iteration step 100: lambda = 179.006926, angle to true eigenvector 2.91e-02 degrees
power iteration step 200: lambda = 179.006930, angle to true eigenvector 3.31e-06 degrees
eigh gives 179.006930; lambda correct to 1e-6 (relative) from step 79; ratio lambda2/lambda1 = 0.9146

4000x2000 rank-20 plus noise: full SVD 2.05 s, our randomized SVD 0.069 s, scikit-learn 0.528 s
top 5 singular values, full: [6366.6916 5996.7693 5833.9204 5569.4532 5084.8999]
top 5 singular values, ours: [6366.6916 5996.7693 5833.9204 5569.4532 5084.8999]
largest relative error in top 10: 1.2e-15
gap 1: a perturbation of size 1e-4 turns the top eigenvector by 0.0057 degrees
gap 0.001: a perturbation of size 1e-4 turns the top eigenvector by 5.6550 degrees

noise only, n=2000, d=500: true covariance is I (all eigenvalues 1)
sample eigenvalues range [0.2530, 2.2584]; Marchenko-Pastur edges [0.2500, 2.2500]
histogram counts: [0, 0, 42, 52, 49, 50, 44, 40, 38, 33, 29, 29, 22, 21, 18, 16, 12, 4, 1, 0]
Marchenko-Pastur expected counts: [0.0, 0.0, 40.5, 52.7, 51.3, 47.8, 44.0, 40.3, 36.8, 33.4, 30.3, 27.2, 24.2, 21.2, 18.1, 14.9, 11.2, 6.0, 0.0, 0.0]

Rust example cross-check, top 3 eigenvalues of G G^T: [142.9061 142.1283 134.4683]
full eigvalsh 57 ms; Lanczos (eigsh) top 3 [142.9061 142.1283 134.4683] in 24 ms using 69 matrix-vector products
```

**Reading it.** The first half reproduces the L2 layers. The power-iteration lines show the eigenvalue settling long before the eigenvector: the eigenvalue is right to six digits from step 79, while the vector still trails by 0.03 degrees at step 100. The randomized SVD recovers the top ten singular values of a 4000×2000 matrix to rounding error in 0.06 to 0.08 s against 1.7 to 2.3 s for the full SVD, because only 20 directions carry signal. The last sections feed the L4 and L6 layers.

## [L3] Derivations

### The spectral theorem

**Claim.** A real symmetric n×n matrix *A* has n real eigenvalues and an orthonormal basis of eigenvectors.

**Step 1: eigenvalues are real.** Let *A***v** = λ**v** with **v** possibly complex, and write **v**̄ for its complex conjugate. Then **v**̄ᵀ*A***v** = λ‖**v**‖². Conjugating and transposing the same number, using *A* real and symmetric, gives **v**̄ᵀ*A***v** = λ̄‖**v**‖². So λ = λ̄.

**Step 2: eigenvectors for different eigenvalues are orthogonal.** If *A***v**₁ = λ₁**v**₁ and *A***v**₂ = λ₂**v**₂, then λ₁**v**₁ᵀ**v**₂ = (*A***v**₁)ᵀ**v**₂ = **v**₁ᵀ*A***v**₂ = λ₂**v**₁ᵀ**v**₂, so (λ₁ − λ₂)**v**₁ᵀ**v**₂ = 0.

**Step 3: a full orthonormal basis, by induction.** Take one unit eigenvector **q**₁ (one exists, since the characteristic polynomial has a root and step 1 makes it real). The subspace of vectors orthogonal to **q**₁ is mapped into itself: if **q**₁ᵀ**x** = 0 then **q**₁ᵀ*A***x** = (*A***q**₁)ᵀ**x** = λ₁**q**₁ᵀ**x** = 0. Restricted to that (n − 1)-dimensional subspace, *A* is still symmetric, so repeat. ∎

Step 3 also covers repeated eigenvalues, where step 2 says nothing: the induction still produces an orthonormal basis, though for a repeated eigenvalue the basis within its eigenspace is not unique.

### The SVD exists, built from the spectral theorem

*A*ᵀ*A* is symmetric PSD, so *A*ᵀ*A* = *V*Λ*V*ᵀ with λᵢ ≥ 0. Set σᵢ = √λᵢ and, for each σᵢ > 0, **u**ᵢ = *A***v**ᵢ / σᵢ. These are orthonormal:

```math
\mathbf{u}_i^\top \mathbf{u}_j = \frac{\mathbf{v}_i^\top A^\top A \mathbf{v}_j}{\sigma_i \sigma_j} = \frac{\lambda_j \, \mathbf{v}_i^\top \mathbf{v}_j}{\sigma_i \sigma_j} = \delta_{ij}
```

Extend them to an orthonormal basis of ℝᵐ to get *U*. By construction *A***v**ᵢ = σᵢ**u**ᵢ for every i (for σᵢ = 0, ‖*A***v**ᵢ‖² = λᵢ = 0), which is *AV* = *U*Σ, that is *A* = *U*Σ*V*ᵀ. Libraries do not compute it this way, because forming *A*ᵀ*A* squares the condition number; they bidiagonalize *A* directly with orthogonal transformations.

### PCA is the direction of maximum variance

The projections of centred data onto a unit vector **u** are *X*ᶜ**u**, with variance **u**ᵀ*S***u**, where *S* is the covariance matrix. Maximize it subject to ‖**u**‖ = 1 with a Lagrange multiplier (chapter [1.9](09-optimization.md)):

```math
\mathcal{L}(\mathbf{u}, \lambda) = \mathbf{u}^\top S \mathbf{u} - \lambda(\mathbf{u}^\top \mathbf{u} - 1), \qquad \nabla_{\mathbf{u}} \mathcal{L} = 2S\mathbf{u} - 2\lambda \mathbf{u} = \mathbf{0}
```

So **u** must be an eigenvector, and the variance it achieves is **u**ᵀ*S***u** = λ. The maximum is the top eigenvalue at the top eigenvector. Asking for the best direction orthogonal to the first gives the second eigenvector, and so on.

The same directions also minimize reconstruction error. For each point, ‖**x**‖² = ‖projection‖² + ‖residual‖² (Pythagoras, since the residual is orthogonal to the subspace). The left side is fixed, so maximizing projected variance and minimizing squared reconstruction error are the same problem.

### Eckart–Young in the spectral norm

**Claim.** For any matrix *B* of rank at most k, ‖*A* − *B*‖₂ ≥ σₖ₊₁, with equality for *A*ₖ.

**Proof.** The null space of *B* has dimension at least n − k, and the span of **v**₁, …, **v**ₖ₊₁ has dimension k + 1. Their dimensions add to more than n, so they share a unit vector **w** = Σᵢ≤ₖ₊₁ cᵢ**v**ᵢ with Σ cᵢ² = 1. Then

```math
\|(A - B)\mathbf{w}\|^2 = \|A\mathbf{w}\|^2 = \sum_{i \le k+1} \sigma_i^2 c_i^2 \ \ge\ \sigma_{k+1}^2
```

so ‖*A* − *B*‖₂ ≥ σₖ₊₁. For *B* = *A*ₖ, *A* − *A*ₖ = Σᵢ>ₖ σᵢ**u**ᵢ**v**ᵢᵀ has largest singular value σₖ₊₁. ∎ The Frobenius version (Mirsky's extension) follows from a similar argument applied to each singular value using Weyl's inequality, stated in the L4 layer.

## [L3] In practice: which routine to call, scaling, signs, cost

### Picking the routine

| You need | Call | Cost | Watch out for |
| --- | --- | --- | --- |
| All eigenpairs of a symmetric matrix | `np.linalg.eigh`, or `scipy.linalg.eigh` with `subset_by_index` for a range | O(n³) | Ascending order; reverse for “top k” |
| Eigenvalues of a general square matrix | `np.linalg.eig` | O(n³) | Complex output; for non-symmetric matrices eigenvectors can be nearly parallel and badly conditioned |
| A full or thin SVD | `np.linalg.svd(A, full_matrices=False)` | O(mn · min(m, n)) | `full_matrices=True` (the default) builds an m×m *U* that can exhaust memory for tall data |
| Top k of a large dense matrix | `sklearn.utils.extmath.randomized_svd`, or `PCA(svd_solver="randomized")` | O(mnk) | Needs a few power iterations when singular values decay slowly |
| Top k of a sparse matrix or a matrix you can only multiply by | `scipy.sparse.linalg.eigsh` or `svds` (Lanczos via ARPACK) | O(k) to O(100k) matrix-vector products | `which="LA"` for largest algebraic, `"LM"` for largest magnitude |
| PCA on far more rows than columns | `PCA(svd_solver="covariance_eigh")` | O(nd² + d³) | Squares the condition number; scikit-learn picks it automatically when there are under 1,000 features and over 10 times as many samples |
| PCA on data that does not fit in memory | `sklearn.decomposition.IncrementalPCA` | one pass, in batches | Slightly less accurate than a full SVD |

The solver policy in the last rows is the one documented for scikit-learn 1.10.0, where `"covariance_eigh"` was added in version 1.5.

### Pitfalls that cost real time

- **Signs are arbitrary.** If **v** is an eigenvector, so is −**v**; singular vectors can flip in pairs (**u**ᵢ, **v**ᵢ) → (−**u**ᵢ, −**v**ᵢ). Different libraries, versions or even thread counts can return different signs, which breaks tests that compare components directly and dashboards that interpret “positive loading”. scikit-learn applies a deterministic sign convention (`svd_flip`); in your own code, align signs before comparing.
- **Repeated or close eigenvalues** make individual eigenvectors unstable, as the L4 layer quantifies; only the subspace they span is well defined.
- **Forgetting to centre** makes the first “component” point roughly at the mean of the data. `TruncatedSVD` skips centring on purpose, so that sparse matrices stay sparse (latent semantic analysis on word counts); know which one you are calling.
- **Mixed units** let the largest-valued feature dominate. Standardize first unless the features share a scale.
- **Leakage.** Fit PCA on training data only and apply the fitted transform to validation and test data; put it inside a scikit-learn `Pipeline` so cross-validation does this automatically.
- **Whitening** divides each component by √λᵢ. It amplifies the small, mostly noisy components, so combine it with truncation.
- **`eig` on a symmetric matrix** can return tiny imaginary parts and eigenvectors that are only nearly orthogonal. Use `eigh`.

### How long things take

On the test machine, the full SVD of a 4000×2000 matrix took about 2 s while a randomized SVD for the top 10 took 0.06 to 0.08 s; a full symmetric eigendecomposition of a 1000×1000 matrix took 52 to 90 ms, and Lanczos found its top three eigenvalues with 69 or 70 matrix-vector products. A dense O(n³) decomposition grows eightfold every time n doubles, so at 50,000×50,000 the full decomposition is a job for a large machine or not an option at all, while top-k methods still run on a laptop.

## [L4] Rust: power iteration with deflation

The crate `spectral` reuses the matrix type from chapter [1.2](02-vectors-and-matrices.md) (as a path dependency) and finds the top k eigenpairs of a symmetric matrix: power iteration finds the largest, *Hotelling deflation* subtracts λ**vv**ᵀ to remove it, and the process repeats. It checks its inputs (square, symmetric), handles a negative dominant eigenvalue by comparing vectors up to sign, and reports non-convergence as an error instead of returning a wrong answer. Rust 1.100.1, edition 2024, no other dependencies.

```rust
//! Chapter 1.3: the top eigenpairs of a symmetric matrix by power iteration
//! with deflation, built on the `matrix` crate from chapter 1.2.

use matrix::{Matrix, dot, norm};

/// One eigenpair and how many iterations it took to find it.
#[derive(Debug, Clone)]
pub struct EigenPair {
    pub value: f64,
    pub vector: Vec<f64>,
    pub iterations: usize,
}

#[derive(Debug, Clone, PartialEq)]
pub enum SpectralError {
    NotSquare(usize, usize),
    NotSymmetric { i: usize, j: usize },
    NoConvergence { iterations: usize },
}

impl std::fmt::Display for SpectralError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            SpectralError::NotSquare(r, c) => write!(f, "matrix is {r}x{c}, not square"),
            SpectralError::NotSymmetric { i, j } => {
                write!(f, "entry ({i}, {j}) differs from ({j}, {i})")
            }
            SpectralError::NoConvergence { iterations } => {
                write!(f, "no convergence after {iterations} iterations")
            }
        }
    }
}

impl std::error::Error for SpectralError {}

fn check_symmetric(a: &Matrix) -> Result<usize, SpectralError> {
    let (r, c) = a.shape();
    if r != c {
        return Err(SpectralError::NotSquare(r, c));
    }
    for i in 0..r {
        for j in (i + 1)..r {
            let scale = a[(i, j)].abs().max(a[(j, i)].abs()).max(1.0);
            if (a[(i, j)] - a[(j, i)]).abs() > 1e-10 * scale {
                return Err(SpectralError::NotSymmetric { i, j });
            }
        }
    }
    Ok(r)
}

/// A deterministic starting vector, so results are reproducible without a random crate.
fn start_vector(n: usize, seed: u64) -> Vec<f64> {
    let mut state = seed.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let mut v: Vec<f64> = (0..n)
        .map(|_| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((state >> 11) as f64 / (1u64 << 53) as f64) - 0.5
        })
        .collect();
    let len = norm(&v);
    v.iter_mut().for_each(|x| *x /= len);
    v
}

/// Largest-magnitude eigenvalue of a symmetric matrix and its unit eigenvector.
/// Stops when the eigenvector changes by less than `tol` (up to sign).
pub fn power_iteration(
    a: &Matrix,
    tol: f64,
    max_iter: usize,
    seed: u64,
) -> Result<EigenPair, SpectralError> {
    let n = check_symmetric(a)?;
    let mut v = start_vector(n, seed);
    for it in 1..=max_iter {
        let mut w = a.matvec(&v).expect("square matrix");
        let len = norm(&w);
        if len == 0.0 {
            // v lies in the null space: the eigenvalue is 0.
            return Ok(EigenPair {
                value: 0.0,
                vector: v,
                iterations: it,
            });
        }
        w.iter_mut().for_each(|x| *x /= len);
        // Compare up to sign: a negative eigenvalue flips the vector each step.
        let same = w
            .iter()
            .zip(&v)
            .map(|(x, y)| (x - y).powi(2))
            .sum::<f64>()
            .sqrt();
        let flipped = w
            .iter()
            .zip(&v)
            .map(|(x, y)| (x + y).powi(2))
            .sum::<f64>()
            .sqrt();
        v = w;
        if same.min(flipped) < tol {
            let av = a.matvec(&v).expect("square matrix");
            return Ok(EigenPair {
                value: dot(&v, &av),
                vector: v,
                iterations: it,
            });
        }
    }
    Err(SpectralError::NoConvergence {
        iterations: max_iter,
    })
}

/// The k largest-magnitude eigenpairs, found one at a time. After each one,
/// Hotelling deflation A <- A - lambda v v^T removes it from the matrix.
pub fn top_k(
    a: &Matrix,
    k: usize,
    tol: f64,
    max_iter: usize,
) -> Result<Vec<EigenPair>, SpectralError> {
    let n = check_symmetric(a)?;
    let mut work = a.clone();
    let mut pairs = Vec::with_capacity(k);
    for idx in 0..k.min(n) {
        let pair = power_iteration(&work, tol, max_iter, idx as u64)?;
        for i in 0..n {
            for j in 0..n {
                work[(i, j)] -= pair.value * pair.vector[i] * pair.vector[j];
            }
        }
        pairs.push(pair);
    }
    Ok(pairs)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn m(n: usize, v: &[f64]) -> Matrix {
        Matrix::from_vec(n, n, v.to_vec()).unwrap()
    }

    #[test]
    fn two_by_two() {
        let a = m(2, &[2.0, 1.0, 1.0, 2.0]);
        let pairs = top_k(&a, 2, 1e-12, 10_000).unwrap();
        assert!((pairs[0].value - 3.0).abs() < 1e-10);
        assert!((pairs[1].value - 1.0).abs() < 1e-10);
        let s = std::f64::consts::FRAC_1_SQRT_2;
        assert!((pairs[0].vector[0].abs() - s).abs() < 1e-8);
    }

    #[test]
    fn tridiagonal_known_spectrum() {
        // Eigenvalues of [[2,-1,0],[-1,2,-1],[0,-1,2]] are 2 + sqrt2, 2, 2 - sqrt2.
        let a = m(3, &[2.0, -1.0, 0.0, -1.0, 2.0, -1.0, 0.0, -1.0, 2.0]);
        let pairs = top_k(&a, 3, 1e-12, 100_000).unwrap();
        let r2 = 2f64.sqrt();
        for (p, want) in pairs.iter().zip([2.0 + r2, 2.0, 2.0 - r2]) {
            assert!((p.value - want).abs() < 1e-9, "{} vs {}", p.value, want);
        }
    }

    #[test]
    fn negative_dominant_eigenvalue() {
        let a = m(2, &[-5.0, 0.0, 0.0, 1.0]);
        let p = power_iteration(&a, 1e-12, 1000, 3).unwrap();
        assert!((p.value + 5.0).abs() < 1e-10);
    }

    #[test]
    fn rejects_bad_input() {
        let rect = Matrix::zeros(2, 3);
        assert_eq!(
            power_iteration(&rect, 1e-9, 10, 0).unwrap_err(),
            SpectralError::NotSquare(2, 3)
        );
        let asym = m(2, &[1.0, 2.0, 0.0, 1.0]);
        assert!(matches!(
            power_iteration(&asym, 1e-9, 10, 0),
            Err(SpectralError::NotSymmetric { .. })
        ));
        // Equal-magnitude eigenvalues +1 and -1: the iteration oscillates and must report it.
        let osc = m(2, &[0.0, 1.0, 1.0, 0.0]);
        assert!(matches!(
            power_iteration(&osc, 1e-12, 50, 1),
            Err(SpectralError::NoConvergence { .. })
        ));
    }
}
```

`src/main.rs` reads the digits covariance that the Python script saves as `digits_cov.csv`, then builds a 1000×1000 Gram matrix *GG*ᵀ (with *G* 1000×100, filled by the same small generator as in chapter [1.2](02-vectors-and-matrices.md)) whose top eigenvalues are deliberately close together:

```rust
//! Top eigenpairs of the digits covariance matrix (exported by ch1_3_linear_algebra.py),
//! then of a 1000 x 1000 Gram matrix whose top eigenvalues are close together.
//! Run with: cargo run --release -- ../../python/digits_cov.csv

use matrix::Matrix;
use spectral::top_k;
use std::time::Instant;

fn read_csv(path: &str) -> Result<Matrix, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut data = Vec::new();
    let mut rows = 0;
    for line in text.lines().filter(|l| !l.trim().is_empty()) {
        for field in line.split(',') {
            data.push(field.trim().parse::<f64>()?);
        }
        rows += 1;
    }
    let cols = data.len() / rows;
    Ok(Matrix::from_vec(rows, cols, data)?)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "../../python/digits_cov.csv".into());
    let cov = read_csv(&path)?;
    let t = Instant::now();
    let pairs = top_k(&cov, 3, 1e-10, 100_000)?;
    let elapsed = t.elapsed();
    println!(
        "digits covariance {:?}: top 3 eigenvalues in {:.1} ms",
        cov.shape(),
        elapsed.as_secs_f64() * 1e3
    );
    for (i, p) in pairs.iter().enumerate() {
        println!(
            "  lambda_{} = {:.6}  ({} iterations)",
            i + 1,
            p.value,
            p.iterations
        );
    }

    // A 1000 x 1000 Gram matrix G G^T with G of shape 1000 x 100 (so its rank is 100).
    let (n, r) = (1000, 100);
    let mut state: u64 = 42;
    let g_data: Vec<f64> = (0..n * r)
        .map(|_| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((state >> 11) as f64 / (1u64 << 53) as f64) - 0.5
        })
        .collect();
    let g = Matrix::from_vec(n, r, g_data)?;
    let t = Instant::now();
    let gram = g.matmul(&g.transpose())?;
    println!(
        "built a {}x{} Gram matrix in {:.0} ms",
        n,
        n,
        t.elapsed().as_secs_f64() * 1e3
    );
    let t = Instant::now();
    let pairs = top_k(&gram, 3, 1e-8, 100_000)?;
    println!(
        "top 3 eigenvalues of the Gram matrix in {:.0} ms:",
        t.elapsed().as_secs_f64() * 1e3
    );
    for (i, p) in pairs.iter().enumerate() {
        println!(
            "  lambda_{} = {:.4}  ({} iterations)",
            i + 1,
            p.value,
            p.iterations
        );
    }
    println!(
        "gap ratios: lambda2/lambda1 = {:.4}, lambda3/lambda2 = {:.4}",
        pairs[1].value / pairs[0].value,
        pairs[2].value / pairs[1].value
    );
    Ok(())
}
```

`cargo test` passes all four tests and clippy is clean. `cargo run --release` printed:

```text
digits covariance (64, 64): top 3 eigenvalues in 0.7 ms
  lambda_1 = 179.006930  (234 iterations)
  lambda_2 = 163.717747  (153 iterations)
  lambda_3 = 141.788439  (65 iterations)
built a 1000x1000 Gram matrix in 23 ms
top 3 eigenvalues of the Gram matrix in 2373 ms:
  lambda_1 = 142.9061  (2672 iterations)
  lambda_2 = 142.1283  (272 iterations)
  lambda_3 = 134.4683  (830 iterations)
gap ratios: lambda2/lambda1 = 0.9946, lambda3/lambda2 = 0.9461
```

**Checking it.** The digits eigenvalues agree with NumPy's `eigvalsh` (179.0069301, 163.71774688, 141.78843909) to every printed digit. For the Gram matrix, the Python script regenerates the same *G* with the same generator and gets 142.9061, 142.1283 and 134.4683, again an exact match.

**What it teaches.** Power iteration's error shrinks by |λ₂/λ₁| per step, so it needs about log(tol)/log|λ₂/λ₁| steps. With a ratio of 0.9946 and a tolerance of 10⁻⁸ that is about 3,400, close to the 2,672 observed. Lanczos (SciPy's `eigsh`, which wraps ARPACK) found the same three eigenvalues with 69 or 70 matrix-vector products in total (ARPACK starts from a random vector), against 3,774 for power iteration, because it keeps every vector it has computed and extracts the best approximation from the whole subspace they span. Power iteration is the right tool when the gap is large or a rough answer is enough (PageRank is the classic case); for close eigenvalues, use a Krylov method such as Lanczos.

## [L4] Theory: variational characterizations and perturbation

Four results answer the questions practitioners actually ask: what is an eigenvalue as an optimization problem, how much do eigenvalues move when the data are noisy, how much do eigenvectors move, and how fast do iterative methods converge. Throughout, *A* is symmetric with eigenvalues λ₁ ≥ λ₂ ≥ … ≥ λₙ.

### Courant–Fischer: eigenvalues as min–max problems

```math
\lambda_k = \max_{\dim S = k} \ \min_{\mathbf{x} \in S,\ \|\mathbf{x}\| = 1} \mathbf{x}^\top A \mathbf{x}
```

The k-th eigenvalue is the best guaranteed Rayleigh quotient over k-dimensional subspaces. For k = 1 it is the PCA variance problem from the L3 layer. The theorem's value is that it turns statements about eigenvalues into statements about optimization, from which the next two results follow in a few lines.

### Weyl: eigenvalues of symmetric matrices are stable

For symmetric *A* and *E*,

```math
|\lambda_i(A + E) - \lambda_i(A)| \le \|E\|_2 \quad \text{for every } i
```

and the same holds for singular values of any matrix: |σᵢ(*A* + *E*) − σᵢ(*A*)| ≤ ‖*E*‖₂. A perturbation of size ε moves every eigenvalue by at most ε, whatever the matrix. Explained-variance curves computed from noisy data are therefore trustworthy as numbers. Non-symmetric matrices carry no such guarantee: the Bauer–Fike theorem bounds the shift by κ(*V*)‖*E*‖, where κ(*V*) is the condition number of the eigenvector matrix, and κ(*V*) can be enormous.

### Davis–Kahan: eigenvectors are only as stable as the gap

Eigenvectors behave very differently. Let δ be the gap between λₖ and the rest of the spectrum. The angle θ between the k-th eigenvector of *A* and of *A* + *E* satisfies, in one standard form,

```math
\sin \theta \ \le\ \frac{2\,\|E\|_2}{\delta}
```

with the same statement for whole eigenspaces (the “sin Θ theorem”). The Python layer shows it plainly. A perturbation of size 10⁻⁴ turns the top eigenvector of diag(1 + gap, 1) by 0.0057 degrees when the gap is 1, but by 5.655 degrees when the gap is 10⁻³, a thousandfold smaller gap giving a thousandfold larger turn. The practical consequence: when two principal components explain nearly the same variance, the individual components are not meaningful and can swap or rotate between bootstrap samples; only the subspace they span is. Report and interpret subspaces, or check component stability by resampling before reading meaning into a loading.

### How fast power iteration converges

Write the start vector in the eigenbasis, **x**₀ = Σ cᵢ**q**ᵢ with c₁ ≠ 0. After k steps the iterate is proportional to Σ cᵢλᵢᵏ**q**ᵢ, so, assuming |λ₁| > |λ₂|,

```math
\tan \theta_k \le \left|\frac{\lambda_2}{\lambda_1}\right|^{k} \tan \theta_0, \qquad |\rho(\mathbf{x}_k) - \lambda_1| = O\!\left(\left|\frac{\lambda_2}{\lambda_1}\right|^{2k}\right)
```

where ρ is the Rayleigh quotient. The eigenvalue error falls twice as fast as the vector error, because the Rayleigh quotient is stationary at an eigenvector: a first-order error in the vector makes only a second-order error in ρ. That is the pattern in the Python output, with the eigenvalue right to six digits from step 79 while the vector still trails by 0.03 degrees at step 100. With λ₂/λ₁ = 0.9146, the vector error should shrink by 0.9146⁵⁰ ≈ 0.0115 every 50 steps; the observed ratio from step 50 to step 100 is 0.0291/2.53 = 0.0115.

Lanczos does far better because after k steps it holds the whole *Krylov subspace* span{**x**, *A***x**, …, *A*ᵏ⁻¹**x**} and picks the best vector in it. Its convergence depends roughly on the square root of the relative gap rather than on the gap itself, through Chebyshev polynomials, which is why 70 products sufficed where power iteration needed 3,774.

## [L4] At scale: randomized SVD, Lanczos, incremental and distributed PCA

A dense SVD costs O(mn · min(m, n)) time and needs the whole matrix in memory. At production sizes you almost never want all the singular vectors anyway, only the top k. Four families of methods deliver them.

### Randomized SVD

The idea of Halko, Martinsson and Tropp (*SIAM Review*, 2011) is that multiplying *A* by a few random vectors gives a sample of its column space that, with overwhelming probability, captures the dominant directions:

1. Draw a random Gaussian matrix Ω of size n×(k + p); an oversampling of p = 5 to 10 extra columns is standard.
2. Form *Y* = *A*Ω, optionally refined by q power iterations *Y* ← *A*(*A*ᵀ*Y*), re-orthonormalizing between them.
3. Orthonormalize: *Y* = *QR*. The columns of *Q* now approximately span the top-k column space.
4. Compute the exact SVD of the small (k + p)×n matrix *Q*ᵀ*A* = *Ũ*Σ*V*ᵀ, and set *U* = *QŨ*.

The cost is O(mn(k + p)) for the products plus O((m + n)(k + p)²) for the small factorizations, and the method touches *A* only through 2q + 2 matrix products, which makes it ideal for data on disk or spread over machines. Its expected error is within a small factor of the optimal σₖ₊₁; power iterations sharpen it to depend on (σₖ₊₁/σₖ)^(2q+1) when the spectrum decays slowly. The 20-line implementation in the Python layer, with p = 10 and q = 2, matched the full SVD to 1.6 × 10⁻¹⁵ in 4% of the time. Ready-made versions: `sklearn.utils.extmath.randomized_svd`, `PCA(svd_solver="randomized")`, and `torch.svd_lowrank` on GPUs.

### Krylov methods for sparse or implicit matrices

When *A* is sparse, or is never formed at all (a Hessian–vector product, a graph Laplacian, a kernel evaluated on the fly), Lanczos for symmetric matrices and Golub–Kahan bidiagonalization for the SVD need only a function that computes *A***x**. SciPy exposes them through `eigsh` and `svds`, which accept a `LinearOperator` exactly as the Python layer does. LOBPCG (`scipy.sparse.linalg.lobpcg`) is a block variant that handles many eigenpairs and preconditioning well. Spectral clustering of a million-node graph and the top eigenvalues of a neural network's Hessian are both computed this way.

### Streaming and incremental

When rows arrive continuously or do not fit in memory, `IncrementalPCA` updates a small SVD batch by batch. Sketching algorithms such as Frequent Directions (Liberty, 2013) keep a deterministic ℓ×d sketch whose covariance approximates the data's with an error bound that shrinks as 1/ℓ, using O(ℓd) memory however many rows pass.

### Distributed

For tall data split by rows across machines, the pattern from chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md) applies: each machine computes a QR factorization of its block, the small R factors are stacked and factorized again (TSQR), and the SVD of the final d×d R gives the singular values and right singular vectors of the whole matrix. When d is modest, summing per-machine *X*ᵀ*X* blocks and taking `eigh` is simpler and fine, as long as the conditioning allows squaring. Apache Spark's `RowMatrix.computeSVD` packages both routes.

| Data | Shape and size | Method |
| --- | --- | --- |
| Fits in memory, dense | up to roughly 10⁴ × 10⁴ | Exact SVD, or randomized if only top k are needed |
| Dense, large, top k only | 10⁵–10⁷ rows | Randomized SVD, on GPU if available |
| Sparse or operator-only | any | Lanczos or LOBPCG (`eigsh`, `svds`, `lobpcg`) |
| Arrives as a stream | unbounded rows | `IncrementalPCA` or Frequent Directions |
| Tall, split across machines | huge n, d up to a few thousand | TSQR, or summed *X*ᵀ*X* then `eigh` |

## [L5] Architecture and trade-offs

### Low rank as a design decision

In systems work, the question is rarely “how do I compute an SVD”. It is “where can I assume low rank, what does it buy, and what does it cost if the assumption is wrong”. Four places where the answer shapes an architecture:

| Where | The low-rank assumption | What it buys | What can go wrong |
| --- | --- | --- | --- |
| Recommender systems | The user–item matrix ≈ *UV*ᵀ with a few dozen to a few hundred latent factors | Predictions for unseen pairs; tiny models; fast retrieval by dot product | Cold start for new users and items; popularity bias; factors drift as tastes change |
| Embedding stores for search and retrieval | Most of an embedding's variance lives in fewer dimensions | PCA from, say, 1,536 to 256 dimensions cuts index memory six-fold and speeds up search | Recall drops on the queries that depended on the discarded directions; measure it on real queries |
| Fine-tuning large models (LoRA) | The weight update Δ*W* = *BA* has small rank r | For a 4096×4096 matrix and r = 8, 65,536 trainable numbers instead of 16.8 million; many adapters can share one base model | Rank too low for tasks far from pre-training; adapters must be merged or served alongside the base model |
| Compressing trained layers | A weight matrix ≈ its truncated SVD | Fewer multiply-adds at inference | Accuracy loss that only fine-tuning after compression recovers |

The recommender row is the Netflix Prize lesson (Koren, Bell and Volinsky, *IEEE Computer*, 2009). Note that there the factorization is *trained* on the observed entries with alternating least squares or SGD, not computed as an SVD: the matrix is mostly missing, and an SVD would treat missing as zero. LoRA (Hu and colleagues, 2021) applies the same idea to the change in a pre-trained weight matrix and is now a default way to fine-tune large language models.

### PCA as a production component

A fitted PCA is a model artifact with three parts: the mean vector, the k×d component matrix, and optionally the variances for whitening. Treat it like any other model:

- **Version it with the downstream model.** A classifier trained on the scores of one PCA fit is meaningless on the scores of another, even one fitted to similar data, because components can reorder, rotate within near-ties (Davis–Kahan) or flip sign. When you refit, align the new components to the old ones (for example by solving an orthogonal Procrustes problem) or retrain everything downstream.
- **Monitor it.** The reconstruction error ‖**x** − *ŷ*‖ of incoming data is a cheap drift and anomaly signal: when new data stop lying near the old subspace, the error rises before accuracy metrics move.
- **Mind the serving cost.** Projecting one input costs about d·k multiply-adds; for d = 1,536 and k = 256 that is about 390,000, negligible next to a neural network but not next to a cache lookup.

### Exact or approximate?

Choose the exact SVD when the matrix fits in memory and you need all of it, or need reproducibility to the last bit for audits. Choose randomized or Krylov methods when you need the top k of anything large; their errors are controlled, reported and usually far below the noise in the data. Choose streaming sketches when the data never stop. A useful rule: if the noise level in your data is ε, there is no point computing singular vectors more accurately than about ε/gap, which Davis–Kahan tells you is all the data can support anyway.

## [L6] Frontier

*Last reviewed 28 November 2026.*

### Random matrix theory: which components are real?

Classical statistics assumes many more samples than features. Modern data often has d comparable to n, and then sample eigenvalues lie even when nothing is there. If the true covariance is the identity, every true eigenvalue is 1, yet the sample covariance of n draws in d dimensions has eigenvalues spread over an interval whose edges, as n and d grow with d/n → γ, converge to

```math
\lambda_{\pm} = \big(1 \pm \sqrt{\gamma}\,\big)^2 \qquad \text{(Marchenko–Pastur, 1967)}
```

and whose histogram follows an explicit density. With n = 2,000 and d = 500, γ = 0.25 and the edges are 0.25 and 2.25:

![Noise alone spreads the eigenvalues from 0.25 to 2.26; every true value is 1. Simulated in ch1_3_linear_algebra.py · n = 2,000, d = 500, 20 bins of width 0.125; theory integrated over each bin](images/03-3-noise-alone-spreads-the-eigenvalues-from.png)

*Simulated in ch1\_3\_linear\_algebra.py · n = 2,000, d = 500, 20 bins of width 0.125; theory integrated over each bin*

The simulated eigenvalues run from 0.253 to 2.258, and the bin counts track the prediction closely; the single value just past 2.25 is a finite-size fluctuation of the kind described by the Tracy–Widom law. The lesson for PCA is blunt: in this setting a “principal component” with variance 2 explains twice the average and means nothing.

Two results make this usable. The *BBP phase transition* (Baik, Ben Arous and Péché, 2005) shows that a real signal direction of strength ℓ added to the noise is detectable only if ℓ > √γ; below that threshold the top sample eigenvector is asymptotically unrelated to it. And Gavish and Donoho (*IEEE Transactions on Information Theory*, 2014) derived the optimal hard threshold for denoising by truncated SVD: for a square n×n matrix with known noise level σ, keep singular values above (4/√3)√n σ, about 2.309√n σ, with a formula for other aspect ratios and for unknown σ. Both replace the elbow and the 90% rule with principled cut-offs.

### Randomized numerical linear algebra

Randomized SVD is one member of a larger family that replaces a big matrix by a random *sketch* that preserves what matters: Johnson–Lindenstrauss projections (chapter [1.11](11-high-dimensional-geometry.md)), sparse sketches such as CountSketch that cost time proportional to the number of nonzeros, Nyström approximations of kernel matrices, and sketch-and-precondition solvers for least squares. Martinsson and Tropp's survey in *Acta Numerica* (2020) is the reference. Active questions include single-pass and streaming guarantees, sketching on GPUs where memory traffic rather than arithmetic is the bottleneck, and low-precision arithmetic inside randomized algorithms.

### Spectra of trained networks

Linear algebra has become a microscope for deep learning:

- **Weight matrices.** Martin and Mahoney (*JMLR*, 2021) found that the singular value distributions of trained layers depart from Marchenko–Pastur in a heavy-tailed way; follow-up work with Peng (Nature Communications, 2021) found that fitted tail exponents track model quality without access to training or test data. Why training produces these tails is not settled.
- **Hessians.** The loss Hessian of a trained network typically shows a bulk of near-zero eigenvalues plus a few large outliers, roughly one per class (Sagun and colleagues, 2017; Ghorbani, Krishnan and Xiao, ICML 2019, who computed full spectra with Lanczos). The outliers set the largest stable learning rate (chapter [1.9](09-optimization.md)).
- **Low intrinsic dimension.** Aghajanyan and colleagues (2020) showed that fine-tuning can succeed inside a random subspace of a few hundred to a few thousand dimensions, the empirical case for LoRA; GaLore (Zhao and colleagues, 2024) projects *gradients* onto a low-rank subspace to cut optimizer memory during full training.

The open problem tying these together is a theory of when and why the matrices that learning produces are approximately low rank or heavy tailed, and how to choose ranks adaptively rather than by hand.

## Summary

- Eigenvectors are directions a matrix only stretches; repeated multiplication is dominated by the eigenvalue of largest magnitude, which governs Markov chains, power iteration and exploding or vanishing products.
- Symmetric matrices have real eigenvalues and orthonormal eigenvectors, *A* = *Q*Λ*Q*ᵀ. Positive semidefinite means all eigenvalues ≥ 0; covariance, Gram and kernel matrices are PSD.
- Every matrix has an SVD, *A* = *U*Σ*V*ᵀ: rotate, stretch, rotate. Singular values give the rank, the norm, the condition number and the best low-rank approximations (Eckart–Young).
- PCA is the SVD of centred data: principal directions are right singular vectors, variances are σᵢ²/(n − 1). On the digits data, 21 of 64 directions keep 90% of the variance.
- Eigenvalues of symmetric matrices are stable (Weyl); eigenvectors are only as stable as the gap around them (Davis–Kahan).
- At scale, compute only what you need: randomized SVD for the top k of dense data, Lanczos for sparse or implicit matrices, streaming sketches for unbounded data.
- When d is comparable to n, noise alone produces spread-out eigenvalues (Marchenko–Pastur); judge components against that baseline.

## Cheat sheet

| Topic | Facts to keep at hand |
| --- | --- |
| Eigen | *A***v** = λ**v** · det(*A* − λ*I*) = 0 · trace = Σλ · det = Πλ · *A*ᵏ = *V*Λᵏ*V*⁻¹ |
| Symmetric | real λ, orthonormal *Q*, *A* = Σ λᵢ**q**ᵢ**q**ᵢᵀ · Rayleigh quotient in \[λₘᵢₙ, λₘₐₓ\] |
| PSD | **x**ᵀ*A***x** ≥ 0 ⇔ all λ ≥ 0 ⇔ *A* = *B*ᵀ*B* |
| SVD | *A* = *U*Σ*V*ᵀ · *A***v**ᵢ = σᵢ**u**ᵢ · σᵢ² = eigenvalues of *A*ᵀ*A* · rank = #σᵢ > 0 |
| Norms | ‖*A*‖₂ = σ₁ · ‖*A*‖*F = √Σσᵢ² · ‖A‖*\* = Σσᵢ · κ = σ₁/σₙ |
| Low rank | *A*ₖ = Σᵢ≤ₖ σᵢ**u**ᵢ**v**ᵢᵀ · ‖*A* − *A*ₖ‖₂ = σₖ₊₁ · ‖*A* − *A*ₖ‖\_F² = Σᵢ>ₖ σᵢ² · storage k(m + n + 1) |
| Pseudo-inverse | *A*⁺ = *V*Σ⁺*U*ᵀ · minimum-norm least-squares solution |
| Perturbation | Weyl: \|Δλᵢ\| ≤ ‖*E*‖₂ · Davis–Kahan: sin θ ≤ 2‖*E*‖₂/gap |
| Iterations | power: error ∝ \|λ₂/λ₁\|ᵏ · Rayleigh quotient error ∝ \|λ₂/λ₁\|²ᵏ · Lanczos far faster for small gaps |
| Noise baseline | Marchenko–Pastur edges (1 ± √(d/n))² for unit-variance noise |
| Code | `eigh` for symmetric · `svd(full_matrices=False)` · `randomized_svd` · `eigsh`/`svds` · `PCA`, `IncrementalPCA`, `TruncatedSVD` |

## Exercises

1. **L2.** Find the eigenvalues and eigenvectors of \[\[4, 1\], \[2, 3\]\] by hand, and check the trace and determinant rules.
2. **L2.** Find the singular values of \[\[1, 1\], \[0, 0\]\]. What is its rank, and what is its best rank-1 approximation?
3. **L2.** Standardize the digits data (`StandardScaler`) before PCA. How many components now reach 90% and 95%? Why does the answer change, and which version would you use for these images?
4. **L3.** Prove that a PSD matrix has nonnegative eigenvalues, and that an invertible matrix *A* has the eigenvalues 1/λᵢ for *A*⁻¹ with the same eigenvectors.
5. **L3.** Show that the principal-component scores *Z* = *X*ᶜ*V* are uncorrelated, with variances equal to the eigenvalues of the covariance matrix.
6. **L3.** A colleague runs `PCA` on a 2-million-by-500,000 sparse TF-IDF matrix and runs out of memory. Explain why, and what to use instead.
7. **L4.** Extend the Rust crate with *orthogonal iteration*: iterate a block of k vectors and re-orthonormalize them after each multiplication with a QR (Gram–Schmidt) step. Compare its iteration count with deflation on the 1000×1000 Gram matrix.
8. **L4.** A sample covariance estimate differs from the true covariance by a matrix *E* with ‖*E*‖₂ = 0.05. The true top two eigenvalues are 3.0 and 2.9. What can you guarantee about the estimated top eigenvalue, and about the estimated top eigenvector?
9. **L5.** A retrieval service stores 100 million embeddings of dimension 1,024 in float32. Compute the index memory before and after PCA to 256 dimensions, and list what you would measure before shipping the change.
10. **L6.** Add a spike ℓ**uu**ᵀ (‖**u**‖ = 1) to the identity covariance in the Marchenko–Pastur simulation, with n = 2,000 and d = 500. For ℓ from 0.1 to 2, plot |**u**ᵀ**v̂**₁|, the overlap of the top sample eigenvector with **u**. Where does it start to rise, and how does that compare with the BBP threshold √γ?

**Answer sketches.** (1) λ² − 7λ + 10 = 0 gives λ = 5 with **v** = (1, 1) and λ = 2 with **v** = (1, −2); 5 + 2 = 7 = trace and 5 × 2 = 10 = det. (2) *A*ᵀ*A* = \[\[1, 1\], \[1, 1\]\] has eigenvalues 2 and 0, so σ = √2 and 0; rank 1; the matrix is already rank 1, so it is its own best rank-1 approximation. (3) 31 components for 90% and 40 for 95% on the test setup. Standardizing gives faint border pixels the same weight as central ones, so variance spreads out; for images in one unit, centring alone is the natural choice. (4) For a unit eigenvector, λ = **v**ᵀ*A***v** ≥ 0; and *A***v** = λ**v** gives **v** = λ*A*⁻¹**v**. (5) *Z*ᵀ*Z*/(n − 1) = *V*ᵀ*SV* = Λ, which is diagonal. (6) `PCA` centres the data, which turns the sparse matrix dense (10¹² numbers); use `TruncatedSVD`, which works on the uncentred sparse matrix. (7) Orthogonal iteration converges at the rate |λₖ₊₁/λₖ| for the whole block, so it avoids paying for the tiny λ₂/λ₁ gap separately. (8) By Weyl the estimate lies in \[2.95, 3.05\]; the gap 0.1 is only twice ‖*E*‖, so Davis–Kahan gives sin θ ≤ 1, no guarantee at all: the top two directions may be mixed. (9) 100 × 10⁶ × 1,024 × 4 bytes = 409.6 GB before and 102.4 GB after; measure recall@k on real queries, latency, and the variance kept. (10) The overlap stays near 0 up to about ℓ = 0.5 = √0.25 and then rises, as the BBP transition predicts; finite n smooths the corner.

## Interview questions

**L2. What does PCA do, and when would you use it?** It finds orthogonal directions of maximum variance and projects data onto the top few: for compression, visualization, denoising and decorrelating features. Centre the data, standardize if units differ, and choose k by variance explained or by downstream validation.

**L3. Why compute PCA with an SVD of the data rather than an eigendecomposition of the covariance?** Forming the covariance squares the condition number and can lose small components to rounding; the SVD works on the data directly. The covariance route is fine, and faster, when there are many more samples than features and the data are well conditioned, which is why scikit-learn uses it automatically in that case.

**L3. What is the condition number, and why does it matter for ML?** σₘₐₓ/σₘᵢₙ: the factor by which a linear solve can amplify relative errors. Large values mean unstable regression coefficients (collinearity), slow gradient descent on quadratic losses, and loss of digits in float32.

**L4. Your top two principal components change completely when you retrain on a fresh sample. Is the pipeline broken?** Probably not: if their eigenvalues are close, Davis–Kahan says the individual vectors are unstable while the two-dimensional subspace is stable. Check the eigengap, compare subspaces (principal angles) rather than vectors, and align components across refits.

**L5. How would you compute the top 100 singular vectors of a 50-million-by-1-million sparse matrix?** Never densify. Use a Krylov method (Lanczos or Golub–Kahan via `svds`) or a randomized SVD that only multiplies by the matrix and its transpose, distributed by row blocks; oversample by about 10 and use a few power iterations. Validate on a sample against an exact method, and budget by passes over the data rather than by flops.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Gilbert Strang, [*Introduction to Linear Algebra*](https://math.mit.edu/~gs/linearalgebra/) (6th edition, 2023), chapters on eigenvalues and the SVD | Clear, example-driven treatment of both decompositions |
| L2 | Deisenroth, Faisal and Ong, [*Mathematics for Machine Learning*](https://mml-book.github.io/), chapters 4 and 10 | Matrix decompositions and PCA derived for ML readers |
| L3 | Trefethen and Bau, *Numerical Linear Algebra* (SIAM, 1997), lectures 4–5 and 24–33 | The SVD in practice and how eigenvalue algorithms really work |
| L4 | Halko, Martinsson and Tropp, [“Finding structure with randomness”](https://arxiv.org/abs/0909.4061), *SIAM Review* (2011) | The randomized SVD, with error bounds and practical advice |
| L4 | Stewart and Sun, *Matrix Perturbation Theory* (Academic Press, 1990) | Weyl, Davis–Kahan and their relatives in full |
| L5 | Hu and colleagues, [“LoRA: Low-rank adaptation of large language models”](https://arxiv.org/abs/2106.09685) (2021) | Low rank as a fine-tuning architecture |
| L6 | Martinsson and Tropp, [“Randomized numerical linear algebra: foundations and algorithms”](https://arxiv.org/abs/2002.01387), *Acta Numerica* (2020) | The modern survey of sketching methods |
| L6 | Martin and Mahoney, [“Implicit self-regularization in deep neural networks”](https://arxiv.org/abs/1810.01075), *JMLR* (2021) | Random matrix theory applied to trained weights |
| L6 | Gavish and Donoho, [“The optimal hard threshold for singular values is 4/√3”](https://arxiv.org/abs/1305.5870), *IEEE Transactions on Information Theory* (2014) | A principled rule for how many singular values to keep |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.2 Vectors and matrices](02-vectors-and-matrices.md) · [1.4 Calculus →](04-calculus.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
