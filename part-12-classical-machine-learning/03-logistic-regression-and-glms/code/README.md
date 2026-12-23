# Chapter 12.3 — Logistic regression and GLMs: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The revision-session example: odds, odds ratio, Newton steps by hand, standard error and confidence interval, checked against statsmodels |
| `python/logistic.py` | Logistic regression by Newton/IRLS and by gradient descent on three breast-cancer features, checked against statsmodels and scikit-learn; odds ratios, deviance, AIC |
| `python/curve_data.py` | The data behind the P(malignant) curve (`curve.csv`, `points.csv`) |
| `python/softmax.py` | Softmax regression on the digits by Newton's method, checked against scikit-learn |
| `python/poisson.py` | Poisson regression by IRLS on the RAND Health Insurance Experiment, overdispersion, robust errors and the negative binomial |
| `python/practice_pipeline.py` | A complete workflow: scaling, cross-validated penalty, scores, a threshold from costs, calibration and class imbalance (writes `reliability.csv`) |
| `python/separation.py` | Separation: what the libraries do, and gradient descent turning toward the maximum-margin direction (writes `separation.csv`) |
| `python/timings.py` | NumPy, scikit-learn and statsmodels timings for 1,000,000 rows × 10 features |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/export_data.py` | Writes the CSV files the Rust crates read, and `reference.csv` with the Python fits to compare against |
| `python/*.csv` | Chart data and the exported datasets |
| `logit-rs/` | Dependency-free Rust: logistic and Poisson GLMs by streaming IRLS, standard errors, a separation check, tests and timings |
| `logit-ext/` | Rust with linfa 0.9.0 and linfa-logistic 0.9.0 (L-BFGS), checked against `logit-rs` and scikit-learn |
| `runs/` | All four runs of each timed program; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the Rust crates' outputs are
`logit-rs.out`, `cargo_test.out` and `logit-ext.out`. Run `python/export_data.py` first, then
the other Python scripts from `python/` and the crates with `cargo run --release` from their own
folders (they read `../python/*.csv`). Printed timings are the fourth of four runs on a two-core
Intel Xeon at 2.3 GHz, one thread.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, statsmodels 0.15.0,
threadpoolctl 3.8.0 and Rust 1.100.1 (edition 2024), on December 15, 2026. `ruff format --check`
and `ruff check` (ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn
ships no type stubs) pass; `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
`cargo test` pass for both crates (logit-rs: 6 tests).

The scripts use scikit-learn 1.10's `alpha` for the penalty strength (`C` is deprecated in 1.10;
`alpha = 1/C`). Two findings about linfa-logistic 0.9.0 that the chapter explains: it returns
the solver's best weights without reporting whether L-BFGS converged, so with its defaults
(`gradient_tolerance` 1e-4, 100 iterations) raw features give weights far from the optimum
without a warning; and it has no separation check, so on separable data it returns finite
weights where the maximum-likelihood estimate does not exist. Standardize the features, tighten
the tolerance, and compare the objective with a second solver.
