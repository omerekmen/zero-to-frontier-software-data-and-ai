# Chapter 12.2 — Regularization: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The five-student example: ridge and lasso lines, λ_max, degrees of freedom, leave-one-out error |
| `python/regularization.py` | Ridge, lasso and elastic net from scratch on the diabetes data, checked against scikit-learn; the lasso path, 10-fold cross-validation with the one-standard-error rule, Bayesian ridge and RidgeCV |
| `python/sparse_recovery.py` | The three experiments with more features than examples (20 seeds each) |
| `python/practice_pipeline.py` | Nested cross-validation of least squares, ridge, lasso and elastic net on 10 and 65 features |
| `python/timings.py` | NumPy and scikit-learn timings for 1,000,000 rows × 10 features |
| `python/geometry.py` | The data behind the constraint-geometry figure |
| `python/export_diabetes.py` | Writes `diabetes.csv`, which the Rust crates read |
| `python/*.csv` | Chart data (`lasso_path.csv`, `ridge_path.csv`, `lasso_cv.csv`, `geometry.csv`) and the diabetes data |
| `regularize-rs/` | Dependency-free Rust: a streaming Gram-matrix builder, ridge by Cholesky, elastic net by coordinate descent, the path, tests and timings |
| `regularize-ext/` | Rust with linfa 0.9.0 and linfa-elasticnet 0.9.0, checked against `regularize-rs` |
| `runs/` | All four runs of each timed program; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the Rust crates' outputs are
`regularize-rs.out`, `cargo_test.out` and `regularize-ext.out`. Run the Python scripts from
`python/` and the crates with `cargo run --release` from their own folders (they read
`../python/diabetes.csv` and `../python/lasso_path.csv`). Printed timings are the fourth of four
runs on a two-core Intel Xeon at 2.1 GHz, one thread.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, threadpoolctl 3.8.0
and Rust 1.100.1 (edition 2024), on December 13, 2026. `ruff format --check` and `ruff check`
(ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn ships no type
stubs) pass; `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and `cargo test`
pass for both crates (regularize-rs: 7 tests).

Two findings about linfa-elasticnet 0.9.0 that the chapter explains: with `l1_ratio = 0`
(pure ridge) its duality-gap stopping test never fires, so it always runs `max_iterations`
sweeps; and `with_intercept(true)` centers y but uses X as given, so center the features first.
