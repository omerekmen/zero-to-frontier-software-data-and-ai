# Chapter 12.9 — Ensembles: code

| Path | What it holds |
| --- | --- |
| `python/tree.py` | One regression tree on gradient pairs (second-order gain, leaf penalty, random features per split); the building block of the scripts below, with XGBoost's rule (x < threshold) or scikit-learn's (x <= threshold) |
| `python/worked_example.py` | The worked example in exact fractions: majority votes, a bootstrap sample, three rounds of AdaBoost, four rounds of gradient boosting and one second-order split, checked against scikit-learn and XGBoost |
| `python/forest.py` | Bagging and random forests from scratch, with the out-of-bag error, against scikit-learn |
| `python/gbdt.py` | Gradient boosting from scratch, against XGBoost's exact method and scikit-learn's `GradientBoosting`; how many trees at three learning rates |
| `python/adaboost.py` | AdaBoost with stumps from scratch, against scikit-learn: bound, test error and margins round by round (writes `adaboost.csv`) |
| `python/flights.py` | Loads the flights (nycflights13), builds the features and the three kinds of split |
| `python/catboost_flights.py` | CatBoost on the flights; needs Python 3.14 (see below) and writes `catboost_flights.json` |
| `python/practice.py` | The split, seven models, the number of trees (writes `trees_curve.csv`), eight knobs, a category with 4,037 values, class weights, and importances, all on the flights |
| `python/stacking.py` | Averages of five different models of the flights, and a logistic regression stacked on them |
| `python/theory.py` | The variance of an average (writes `variance.csv`), out-of-bag against test error, Breiman's bound, the contraction of L2 boosting, bias and variance against rounds, and label noise |
| `python/timings.py` | 100 trees fitted to 10,000 to 1,000,000 rows on one thread, scoring in a batch and row by row, and LightGBM with early stopping |
| `python/export_for_rust.py` | Writes the data and XGBoost's reference answers that the crates read |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv`, `*.json`, `*.f32` | Chart data, and the data and reference answers for the crates (`syn_x.f32` and `syn_y.u8`, 89 MB, are not in this repository: `export_for_rust.py` writes them) |
| `ensembles-rs/` | Dependency-free Rust: random forests grown on several threads with an out-of-bag score, second-order gradient boosting on histograms with missing values, 6 tests, and timings |
| `ensembles-ext/` | Rust with linfa-ensemble 0.9.0 and perpetual 2.6.2 checked against `ensembles-rs`, and a reader that serves an XGBoost JSON model with categories and missing values |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `fit_times.py` (writes the fit-time chart's `python/fit_times.csv`), `log.txt` and `machine.txt`; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the crates' outputs are `ensembles-rs.out`,
`cargo_test.out` and `ensembles-ext.out`, and Python's timings are `python/timings.out` and
`python/timings_catboost.out`; each timing output is a copy of the fourth run.

**Running.** Run the Python scripts from `python/`, `catboost_flights.py` before `practice.py`,
and `export_for_rust.py` before the crates. The data come from scikit-learn (breast cancer,
diabetes, digits), from the package nycflights13 0.0.3 (every departure from New York in 2013,
CC0; its files are read directly, because its loader needs `pkg_resources`, which setuptools has
dropped) or from a generator, so nothing is downloaded at run time. Run the crates with
`cargo run --release` from their own folders, and `cargo test --release` in `ensembles-rs`.

**CatBoost** 1.2.10 has no wheels for Python 3.15 yet, so `catboost_flights.py` and
`timings.py catboost` run on Python 3.14; everything else runs on 3.15.

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both
crates) runs `timings.py`, `timings.py catboost`, `ensembles-rs` and `ensembles-ext` in turn,
four rounds, about 50 minutes. A cell is the best of three calls, or of as many as start within
20 seconds; the chapter gives ranges over the four runs (`cd runs && python ranges.py`). The
machine is a shared cloud VM with two cores, an Intel Xeon at 2.30 GHz and 7 GB of memory;
programs use one thread unless their output says otherwise. A cell can differ noticeably between
runs, so compare within a run. Set `PYTHON` and `PYTHON314` to choose the interpreters.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, scikit-learn 1.10.0,
XGBoost 3.5.0 (`xgboost-cpu`), LightGBM 4.7.0 and threadpoolctl 3.8.0; with Python 3.14.6 and
CatBoost 1.2.10; and with Rust 1.100.1 (edition 2024), on December 22, 2026. `ruff format
--check` and `ruff check` (ruff 0.17.8) and `mypy --ignore-missing-imports` (mypy 2.5.0) pass;
`cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both crates, and
`cargo test` passes for ensembles-rs (6 tests). linfa 0.9.0 depends on ndarray 0.16 and rand
0.8, so `ensembles-ext` pins them.

Findings that the chapter explains:

1. `gbdt.py` and `ensembles-rs` reproduce XGBoost's exact method: the same number of leaves and
   the same margins to single precision, in Rust bit for bit on the digits, with and without
   missing values. That needs XGBoost's order of scanning (missing values on the right first, then
   on the left), its tie rule and its midpoint thresholds.
2. XGBoost sends x < threshold left, scikit-learn x <= threshold. On diabetes, 5 of 133 test
   patients lie exactly on a threshold and differ by up to 3 points between the two rules.
3. XGBoost 3.5 reports gains, and reads `gamma`, without the factor 1/2 of the textbook formula.
   Its default for categories is now one-hot splits (`max_cat_to_onehot` unlimited; 4 restores the
   old behaviour), and `scale_pos_weight` applies to logistic objectives only. A category that was
   not in training raises an error at prediction; scikit-learn and LightGBM treat it as missing.
4. LightGBM 4.7 ignores `subsample` unless `subsample_freq` is above 0. scikit-learn's
   `HistGradientBoostingClassifier` keeps the trees of the patience rounds after early stopping
   (`n_iter_` counts them); XGBoost, LightGBM and CatBoost drop them.
5. On the flights, the split decides the score: AUC 0.786 on random rows, 0.722 on other days,
   0.688 on later months, and an out-of-bag AUC of 0.773 for a forest that reaches 0.721 on other
   days. The four boosting libraries lie within 0.0012 of each other in log loss.
6. Averaging different models helps more than any single setting: XGBoost and the forest together
   gain 0.0033 in log loss, all five models 0.0038; stacking them gains no more.
7. The aircraft (4,037 values) adds nothing with careful encodings; its naive share of late flights
   costs 0.0099 in log loss, XGBoost's partition splits 0.0082 and LightGBM's grouping 0.0051.
8. linfa-ensemble 0.9.0 draws the features of a forest once per tree, with replacement, not per
   split as Breiman's forests do. It decides ties in its majority vote by the iteration order of a
   `HashMap`, so one fitted forest with an even number of trees can answer the same question
   differently twice (3 of 171 predictions changed in 100 repetitions with 10 trees).
9. perpetual 2.6.2 needs no validation set and no learning rate, only a `budget`, and stops on its
   own. With a budget of 0.5 on 100,000 rows it reaches an accuracy of 0.924 in 127 to 146
   seconds on one thread, where LightGBM with early stopping reaches 0.914 in 8 to 15.
10. On one thread, 100 boosted trees on 1,000,000 rows take 10 to 15 seconds in scikit-learn,
    XGBoost, LightGBM and `ensembles-rs`, and 23 to 30 in CatBoost, whose symmetric trees score
    100,000 rows in 0.016 to 0.021 seconds, five times faster than XGBoost's.
11. `ensembles-ext` reads the flights model from XGBoost's JSON in 5 to 7 ms and reproduces its
    margins bit for bit on 9,310 flights, at 7 microseconds per flight.
