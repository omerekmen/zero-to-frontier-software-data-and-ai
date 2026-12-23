# Part I: Mathematical foundations

[Contents](../README.md) · [Roadmap](../ROADMAP.md)

Part I holds every piece of mathematics the rest of the series uses, from school algebra up to research tools, and puts each idea to work in Python, and in Rust where speed or safety matters. Its twelve chapters form four pillars: linear algebra (1.2–1.3), calculus and differentiation (1.4–1.6), probability, statistics and information (1.7, 1.8, 1.10), and optimization and numerics (1.9, 1.11, 1.12).

The chapters recap the mathematics rather than re-prove all of it. A proof appears where machine learning uses the argument itself, for example the spectral theorem behind PCA or the concentration bounds behind generalization.

## Who should read what

| Reader | Start with | Then |
| --- | --- | --- |
| Newcomer or intern (L1) | 1.1, then the L1 layers of 1.2, 1.4 and 1.7 | Part II; come back to each chapter when a later chapter points here |
| Junior engineer (L2) | The L2 layers of every chapter, with the Python listings | Part XII, which uses 1.2, 1.4, 1.7 and 1.9 directly |
| Mid-level engineer (L3) | Derivations and In practice layers; 1.6, 1.9 and 1.12 matter most day to day | Part XIII (deep learning) |
| Math graduate | Skim the Formal setup layers as recaps and check the notation below | The In practice, Rust and At scale layers, where the ML-specific uses are |
| Senior or architect (L4–L5) | At scale and Architecture layers of 1.6, 1.9 and 1.12 | Parts XV and XVII |
| Researcher (L6) | Theory and Frontier layers of 1.3, 1.7, 1.9 and 1.11 | Part XIX |

## Chapters

Each chapter uses the layered L1–L6 template from [the roadmap](../ROADMAP.md). A chapter skips layers that do not apply; 1.1, for example, stops at L1.

| Ch | Chapter | Covers | Levels | Status |
| --- | --- | --- | --- | --- |
| 1.1 | [Math warm-up](01-math-warm-up.md) | Numbers, sets, functions, exponents and logarithms, sums, reading notation | L1 | In review |
| 1.2 | [Vectors and matrices](02-vectors-and-matrices.md) | Vectors, dot products, norms, matrices as maps, inverses, rank | L1–L3 | In review |
| 1.3 | [Linear algebra in depth](03-linear-algebra-in-depth.md) | Eigenvalues, spectral theorem, SVD, PCA, low-rank approximation, matrix norms | L2–L6 | In review |
| 1.4 | [Calculus](04-calculus.md) | Limits, derivatives, chain rule, Taylor series, integrals, gradients | L1–L3 | In review |
| 1.5 | [Matrix calculus](05-matrix-calculus.md) | Jacobians, matrix derivatives, layouts, Hessians; least squares, softmax, attention | L3–L5 | In review |
| 1.6 | [Automatic differentiation](06-automatic-differentiation.md) | Forward and reverse mode, computational graphs, a backprop engine, checkpointing | L2–L5 | In review |
| 1.7 | [Probability](07-probability.md) | Probability spaces, distributions, expectation, Bayes, limit theorems, concentration | L1–L6 | In review |
| 1.8 | [Statistics and inference](08-statistics-and-inference.md) | Estimators, maximum likelihood, intervals, tests, bootstrap, Bayesian inference | L1–L5 | In review |
| 1.9 | [Optimization](09-optimization.md) | Convexity, gradient methods, momentum, Newton, constraints, stochastic methods | L2–L6 | In review |
| 1.10 | [Information theory](10-information-theory.md) | Entropy, cross-entropy, KL divergence, mutual information | L2–L5 | In review |
| 1.11 | [High-dimensional geometry](11-high-dimensional-geometry.md) | Curse of dimensionality, concentration of measure, random projections | L3–L6 | In review |
| 1.12 | [Numerical computing](12-numerical-computing.md) | Floating point, cancellation, conditioning, stable algorithms, mixed precision | L2–L5 | In review |

## Reading order

![Start at 1.1, read each pillar top down; the fourth needs the other three. Part I reading order · 1.1 plus four pillars](images/overview-1-start-at-1-1-read-each.png)

*Part I reading order · 1.1 plus four pillars*

Arrows mean “builds on”. The last line of each box names every prerequisite, including those in other pillars, so 1.9 Optimization waits for both 1.3 and 1.5. The four pillars are otherwise independent: a reader who needs probability first can go 1.1, 1.4, 1.7 and skip linear algebra until later.

## Notation

Part I fixes the notation the whole series uses. A chapter that departs from it says so at the point of departure.

| Symbol | Meaning | Example |
| --- | --- | --- |
| *a*, *x*, *λ* | Scalars: plain italic letters | *λ* = 0.1 |
| **x**, **w** | Vectors: bold lowercase, columns by default | **x** ∈ ℝⁿ |
| *A*, *X* | Matrices: uppercase | *X* ∈ ℝ^(n×d), n rows of d features |
| *xᵢ*, *Aᵢⱼ* | Entry i of a vector; row i, column j of a matrix | *A*₁₂ |
| **x**⁽ⁱ⁾ | The i-th example in a dataset | **x**⁽³⁾ is the third training input |
| *A*ᵀ | Transpose | **x**ᵀ**y** is a dot product |
| ⟨**x**, **y**⟩ | Inner product (the dot product unless stated) | ⟨**x**, **x**⟩ = ‖**x**‖² |
| ‖**x**‖ | Euclidean norm; other norms carry a subscript | ‖**x**‖₁, ‖*A*‖\_F |
| *I*, **0**, **1** | Identity matrix, zero vector, all-ones vector | *A* + *λI* |
| ℝ, ℝⁿ, ℝ^(m×n) | Real numbers, n-vectors, m-by-n matrices |  |
| ∇*f*, ∂*f*/∂*x*, *J*, ∇²*f* | Gradient, partial derivative, Jacobian, Hessian | ∇*L*(**w**) |
| *P*(*A*), *p*(*x*) | Probability of an event; density or mass function | *p*(*y* \| **x**) |
| 𝔼\[*X*\], Var(*X*), Cov(*X*, *Y*) | Expectation, variance, covariance | 𝔼\[*X*\] = *μ* |
| *X* \~ N(*μ*, *σ*²) | *X* follows the stated distribution |  |
| *ŵ*, *θ̂* | Hats mark estimates computed from data |  |
| log | Natural logarithm; log₂ when bits are meant | log 1 = 0 |
| := | Defined as | *f*(*x*) := *x*² |
| argmin | The point where the minimum is reached, not the minimum value | argminₓ (*x* − 3)² = 3 |
| *O*(·) | Grows no faster than, up to a constant | matrix multiply is *O*(*n*³) |

Formulas appear in display blocks like the one below. In running text they are written in plain words and symbols.

```math
\hat{\mathbf{w}} = \arg\min_{\mathbf{w}} \frac{1}{n} \sum_{i=1}^{n} \big(y^{(i)} - \mathbf{w}^\top \mathbf{x}^{(i)}\big)^2
```

## Code for this part

Every number in Part I comes from running a program listed in its chapter, and each chapter prints its programs in full. The complete set, 18 Python scripts and 11 Rust crates with their saved outputs and the data behind the charts, is in the folder [`code`](code/).

**Tested with.** Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0 and SymPy 1.14.0; Rust 1.100.1 (edition 2024), all rechecked on December 11, 2026. Timings were measured on two-core Intel Xeon cloud machines at 2.1 to 2.3 GHz. Expect different absolute times on your hardware but similar ratios; errors, iteration counts and test results should match exactly.

**Running.** Each script runs on its own and prints its results:

```text
cd python
python3 ch1_9_optimization.py

cd rust/optim
cargo test --release      # the crate's unit tests
cargo run --release       # the chapter's demo
```

Some crates depend on others by relative path, on `matrix` (chapter [1.2](02-vectors-and-matrices.md)) or `prob` (chapter [1.7](07-probability.md)), so keep the `rust/` directory together. In the final check for this release, all 18 scripts reproduced their saved outputs apart from timings, all 52 Rust tests passed, and `cargo clippy` reported no warnings in any crate.

| Chapter | Python | Rust crate |
| --- | --- | --- |
| 1.1 | [ch1\_1\_warmup.py](01-math-warm-up.md) | — |
| 1.2 | [ch1\_2\_vectors\_matrices.py](02-vectors-and-matrices.md) | matrix |
| 1.3 | [ch1\_3\_linear\_algebra.py](03-linear-algebra-in-depth.md) | spectral |
| 1.4 | [ch1\_4\_calculus.py](04-calculus.md) | calculus |
| 1.5 | [ch1\_5\_matrix\_calculus.py](05-matrix-calculus.md) | linlayer |
| 1.6 | [ch1\_6\_autodiff.py](06-automatic-differentiation.md) | autodiff |
| 1.7 | [ch1\_7\_probability.py](07-probability.md) | prob |
| 1.8 | [ch1\_8\_statistics.py, ch1\_8\_experiments.py](08-statistics-and-inference.md) | inference |
| 1.9 | [ch1\_9\_optimization.py, ch1\_9\_momentum\_theory.py, ch1\_9\_tuning.py, ch1\_9\_edge\_of\_stability.py](09-optimization.md) | optim |
| 1.10 | [ch1\_10\_information.py, ch1\_10\_language.py](10-information-theory.md) | infotheory |
| 1.11 | [ch1\_11\_geometry.py, ch1\_11\_systems.py](11-high-dimensional-geometry.md) | hdgeom |
| 1.12 | [ch1\_12\_numerics.py](12-numerical-computing.md) | numerics |

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
