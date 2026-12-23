# Chapter 12.1 — Linear regression: code

| Path | What it holds |
| --- | --- |
| `python/linear_regression.py` | Normal equations, lstsq and gradient descent on the five-student example |
| `python/multi_feature_demo.py` | A from-scratch solver checked against scikit-learn |
| `python/conditioning_demo.py` | Condition numbers, and the error of normal equations, QR and SVD |
| `python/practice_pipeline.py` | The end-to-end practice pipeline with statsmodels |
| `python/double_descent.py` | The double-descent simulation behind the chapter's chart |
| `python/numpy_timings.py` | NumPy timings for 1,000,000 rows × 10 features |
| `linreg-rs/` | Dependency-free Rust: a streaming accumulator, tests and timings |
| `linreg-ext/` | Rust with linfa and a rayon-parallel accumulator |

Every script's saved output is next to it (`.out`); the Rust crates' outputs are `linreg-rs.out` and
`linreg-ext.out`. Timings are the fourth of four runs on a two-core Intel Xeon at 2.1 GHz.

Tested with Python 3.15.2, NumPy 2.5.5 (with its bundled OpenBLAS), scikit-learn 1.10.0,
statsmodels 0.15.0 and Rust 1.100.1 (edition 2024), rechecked on December 12, 2026.
`cargo fmt --check`, `cargo clippy -- -D warnings` and `cargo test --release` pass (linreg-rs: 5 tests);
the Rust code was formatted with rustfmt on December 13, 2026.
