# Chapter 12.4 — Evaluation and metrics: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The ten-email spam example: the confusion matrix, every rate, ROC AUC by counting pairs, average precision, log loss, the Brier score and regression errors by hand |
| `python/metrics.py` | Every metric from scratch (counts, rates, MCC, ROC and AUC two ways, AP, log loss, Brier, ECE, multi-class averages, regression errors), checked against scikit-learn on breast cancer, digits and diabetes |
| `python/curves.py` | ROC and precision–recall curves for a rare outcome (RAND, 10 or more visits) on the observed test set and on test sets resampled to 50% and 1% positive (writes `curves.csv`) |
| `python/practice_pipeline.py` | Leakage from feature selection before the split, baselines, F1 against the threshold and the F1*/2 rule, and tuning on the test set (writes `thresholds.csv`) |
| `python/uncertainty.py` | Wald, Wilson and bootstrap intervals, McNemar's test, DeLong and Hanley–McNeil standard errors, test-set sizes and the winner's curse (writes `rand_test_scores.csv` and `winners_curse.csv`) |
| `python/timings.py` | ROC AUC over 10,000,000 scores: scikit-learn, ranks, sorting, and one-pass binned histograms |
| `python/exercises_check.py` | The numbers in the exercise answer sketches, and the Hanley–McNeil standard error quoted in the scale layer |
| `python/*.csv` | Chart data, and the RAND test scores the Rust crates read |
| `metrics-rs/` | Dependency-free Rust: confusion counts, ROC AUC, AP, log loss, Brier, DeLong's test and a mergeable binned AUC, with tests and timings |
| `metrics-ext/` | Rust with linfa 0.9.0: its confusion matrix and ROC AUC checked against `metrics-rs` |
| `runs/` | All four runs of each timed program; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the Rust crates' outputs are
`metrics-rs.out`, `cargo_test.out` and `metrics-ext.out`. The Python scripts load their data
from scikit-learn and statsmodels, so nothing needs downloading. Run them from `python/`; run
`uncertainty.py` before the crates, which read `../python/rand_test_scores.csv`. Run the crates
with `cargo run --release` from their own folders. Printed timings are the fourth of four runs
on a two-core Intel Xeon at 2.1 GHz, one thread.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, statsmodels 0.15.0,
threadpoolctl 3.8.0 and Rust 1.100.1 (edition 2024), on December 16, 2026. `ruff format --check`
and `ruff check` (ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn
ships no type stubs) pass; `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`
pass for both crates, and `cargo test` passes for metrics-rs (7 tests).

Two findings about linfa 0.9.0 that the chapter explains:

1. `ConfusionMatrix::precision()` and `recall()` are swapped when the matrix is built in the
   documented order, `predictions.confusion_matrix(&truth)`: the rows are predictions, but
   precision divides by a column total. On the worked example linfa reports precision 0.75 and
   recall 0.60 instead of 0.60 and 0.75. Building it as `truth.confusion_matrix(&predictions)`
   gives the right values; linfa's own test `test_cm_metrices` encodes the swap.
2. The ROC curve's true and false positive counts are kept in `f32`, which stops counting
   exactly at 2^24 = 16,777,216. With 20,000,000 scores (19,000,612 negatives) linfa's ROC AUC
   is 0.825635 against an exact 0.760231; at 10,000,000 scores it is already off by 2.6e-4.

`metrics-rs` keeps counts in `u64` and sorts (score, label) pairs, so it has neither problem.
