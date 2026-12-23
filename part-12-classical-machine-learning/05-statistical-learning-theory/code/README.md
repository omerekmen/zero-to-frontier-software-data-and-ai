# Chapter 12.5 — Statistical learning theory: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The four small examples by hand: bias and variance of a shrunk mean, shattering by thresholds and intervals, finite-class sample sizes and the VC gap, and an exact Rademacher complexity with Massart's bound |
| `python/bias_variance.py` | Squared bias, variance and noise for polynomial fits of degree 0 to 10 to sin(2πx), from 2,000 training sets of 25 points (writes `bias_variance.csv`) |
| `python/capacity.py` | Growth functions counted with a linear program against Cover's formula, shattering checks, Rademacher estimates against their bounds for thresholds, intervals and linear classes, and random labels on 40 points (writes `separable.csv`) |
| `python/practice_pipeline.py` | Learning curves for three models on the digits data, a validation curve over the penalty, and training on shuffled labels (writes `learning_curves.csv`) |
| `python/double_descent.py` | Minimum-norm least squares and ridge on 5 to 10,000 random Fourier features with 100 training points, 20 repetitions (writes `double_descent.csv` and the `dd_*.csv` files the Rust crate reads) |
| `python/timings.py` | Primal, dual and `lstsq` ridge at n = 500, and a Rademacher estimate for intervals at n = 100,000 with 1,000 sign vectors, on one thread |
| `python/exercises_check.py` | The numbers in the exercise answer sketches and the lower bound quoted in the theory layer |
| `python/*.csv` | Chart data, and the double-descent data and reference errors for `slt-ext` |
| `slt-rs/` | Dependency-free Rust: a SplitMix64 generator, exact one-pass suprema for thresholds, intervals and linear classes, Rademacher estimates, Sauer's lemma, finite-class and VC bounds, Massart's bound, with tests and timings |
| `slt-ext/` | Rust with nalgebra 0.35.0: one repetition of the double-descent experiment checked against NumPy, and primal, dual and SVD timings |
| `runs/` | All four runs of each timed program; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the Rust crates' outputs are
`slt-rs.out`, `cargo_test.out` and `slt-ext.out`. The Python scripts simulate their data or load
it from scikit-learn, so nothing needs downloading. Run them from `python/`; run
`double_descent.py` before `slt-ext`, which reads `../python/dd_*.csv`. Run the crates with
`cargo run --release` from their own folders. Printed timings are the fourth of four runs on a
two-core Intel Xeon at 2.3 GHz, one thread.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, threadpoolctl 3.8.0
and Rust 1.100.1 (edition 2024), on December 17, 2026. `ruff format --check` and `ruff check`
(ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn ships no type
stubs) pass; `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both
crates, and `cargo test` passes for slt-rs (7 tests).

Two findings that the chapter explains:

1. Rust is 24 to 28 times faster than NumPy on the Rademacher estimate. NumPy has to build
   100 × 100,000 arrays of float signs and scan them twice; `slt-rs` draws 64 signs per random
   number and finds each supremum in one pass.
2. nalgebra 0.35.0 reproduces NumPy's double-descent test errors to within 6.8e-13, but its
   dense solvers are slower than the OpenBLAS and LAPACK routines NumPy calls. Run by run, it is
   1.2 to 6 times slower on products and Cholesky factorizations and 5 to 38 times slower on the
   SVD, the gap widening with the number of features. nalgebra is built for small and
   fixed-size matrices; for large dense problems use a library built on blocked kernels or on
   LAPACK itself.
