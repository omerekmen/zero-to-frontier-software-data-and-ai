# Part I — Mathematics for machine learning: code

Python scripts and Rust crates for chapters 1.1–1.12. Every number quoted in the chapters
comes from running these programs. Saved outputs (`*.out`, `*.tests`, `*.runs`) and the CSV files
behind the charts are included.

## Tested with

- Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, SymPy 1.14.0 (rechecked December 2026)
- Rust 1.100.1 (edition 2024), cargo 1.100.1; `cargo fmt --check`,
  `cargo clippy --release --all-targets -- -D warnings` and `cargo test --release` pass in every crate
  (code formatted with rustfmt on December 13, 2026)
- Two-core Intel Xeon cloud machines (2.1–2.3 GHz). Timings will differ on other hardware;
  the deterministic numbers (errors, iteration counts, test results) should not.

## Running

    cd python
    python3 ch1_9_optimization.py          # any script; each prints its results

    cd rust/optim
    cargo test --release                   # unit tests
    cargo run --release                    # the chapter's demo

Crates that use random numbers depend on `rust/prob` by path; keep the directory layout.

## Contents

| Chapter | Python | Rust crate |
| --- | --- | --- |
| 1.1 Math warm-up | ch1_1_warmup.py | — |
| 1.2 Vectors and matrices | ch1_2_vectors_matrices.py | matrix |
| 1.3 Linear algebra in depth | ch1_3_linear_algebra.py | spectral |
| 1.4 Calculus | ch1_4_calculus.py | calculus |
| 1.5 Matrix calculus | ch1_5_matrix_calculus.py | linlayer |
| 1.6 Automatic differentiation | ch1_6_autodiff.py | autodiff |
| 1.7 Probability | ch1_7_probability.py | prob |
| 1.8 Statistics and inference | ch1_8_statistics.py, ch1_8_experiments.py | inference |
| 1.9 Optimization | ch1_9_optimization.py, ch1_9_momentum_theory.py, ch1_9_tuning.py, ch1_9_edge_of_stability.py | optim |
| 1.10 Information theory | ch1_10_information.py, ch1_10_language.py | infotheory |
| 1.11 High-dimensional geometry | ch1_11_geometry.py, ch1_11_systems.py | hdgeom |
| 1.12 Numerical computing | ch1_12_numerics.py | numerics |
