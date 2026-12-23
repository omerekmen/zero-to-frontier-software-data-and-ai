# Chapter 12.8 — Decision trees: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The worked example by hand: Gini of the 14 students, every candidate split, the grown tree, the weakest-link pruning path, and a regression split on six points |
| `python/cart.py` | CART from scratch (sorted cumulative scan, Gini, entropy and squared error, cost-complexity pruning path), checked against scikit-learn's `DecisionTreeClassifier` and `DecisionTreeRegressor` on breast cancer and diabetes; tied splits and the effect of `random_state` |
| `python/impurity.py` | Gini, entropy and misclassification for two classes (writes `impurity.csv`), the classic example where misclassification cannot tell two splits apart, how often Gini and entropy choose the same split, and their cross-validated accuracy |
| `python/practice.py` | Choosing the size (`max_depth`, `min_samples_leaf`, `max_leaf_nodes`, `ccp_alpha`; writes `alpha_curve.csv`), missing values, a categorical feature with `categorical_features`, impurity against permutation importance, a readable depth-3 tree, extrapolation, and instability under bootstrap samples |
| `python/theory.py` | Bias and variance against depth (writes `bias_variance.csv`), consistency against a known Bayes error, a diagonal boundary, and greedy against searched splits on XOR |
| `python/timings.py` | Exact trees against a single histogram tree (`HistGradientBoostingClassifier` with one iteration) for n = 10,000 to 1,000,000, and fully grown exact trees, on one thread |
| `python/export_for_rust.py` | Writes the breast-cancer split and scikit-learn's predictions (`bc_*.csv`), the digits (`digits.csv`) and the synthetic data of `timings.py` (`syn_x.f32`, `syn_y.u8`) that the crates read |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv` | Chart data, and the data and reference answers for the crates (`syn_x.f32` and `syn_y.u8`, 89 MB, are not in this repository: `export_for_rust.py` writes them) |
| `trees-rs/` | Dependency-free Rust: Gini, entropy and squared error, exact CART on a flat `Vec<Node>`, binning to at most 256 bins and histogram trees with the subtraction trick, 6 tests, and timings |
| `trees-ext/` | Rust with linfa 0.9.0, linfa-trees 0.9.0 and ndarray 0.16: linfa-trees checked against scikit-learn and `trees-rs`, small cases that show its behaviour, and timings |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `fit_times.py` (writes the fit-time chart's `python/fit_times.csv`), `log.txt` and `machine.txt`; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the crates' outputs are `trees-rs.out`,
`cargo_test.out` and `trees-ext.out`, and `python/timings.out`; each timing output is a copy of
the fourth run.

**Running.** Run the Python scripts from `python/`. They load their data from scikit-learn
(breast cancer, diabetes, wine, digits) or simulate it, so nothing is downloaded. Run
`export_for_rust.py` before the crates. Run the crates with `cargo run --release` from their own
folders, and `cargo test --release` in `trees-rs`.

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both
crates) runs `timings.py`, `trees-rs` and `trees-ext` in turn, four rounds, about 25 minutes.
Every cell is the best of 3 calls; the chapter gives ranges over the four runs
(`cd runs && python ranges.py`). The machine is a shared cloud VM with two cores, an Intel Xeon
at 2.10 GHz and 7 GB of memory, and one thread per program; a cell can differ noticeably between
runs, so compare within a run. Set `PYTHON` to choose the interpreter the scripts use.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, threadpoolctl 3.8.0
and Rust 1.100.1 (edition 2024), on December 18, 2026. `ruff format --check` and `ruff check`
(ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn ships no type
stubs) pass; `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both
crates, and `cargo test` passes for trees-rs (6 tests). linfa 0.9.0 depends on ndarray 0.16,
so `trees-ext` pins it.

Findings that the chapter explains:

1. linfa-trees 0.9.0 misses splits on repeated values. It sorts each feature once for the whole
   data set and walks that global order in every node, skipping rows of other nodes; before
   scoring a threshold it checks whether the next row in the global order has an equal value,
   but that row may belong to another node, so the threshold is never scored. On the digits
   (pixel values 0 to 16) its fully grown tree reaches training accuracy 0.8542, where
   scikit-learn and `trees-rs` reach 1; on four rows with y = x1 AND x2 the result depends on
   the row order (0.75 or 1).
2. linfa-trees treats values closer than 1e-5 as equal (an absolute tolerance), so it cannot
   split x = 0, 1e-6, 2e-6, 3e-6; scikit-learn's tolerance is 1e-7 (exercise 1).
3. linfa-trees fits with x <= threshold, as documented, but predicts with x < threshold, so a
   point exactly on a threshold goes the other way.
4. linfa-trees merges subtrees whose leaves all predict the same class after fitting, so its leaf
   counts differ from scikit-learn's; its `min_impurity_decrease` must be at least f32's machine
   epsilon (1.19e-7; the default is 1e-5).
5. Because of the global order, every linfa-trees node scans all n rows of every feature: a fully
   grown tree grows 7.4 to 8.3 times from 10,000 to 30,000 rows, close to n². Timings (ranges
   over the four runs, depth 10): `trees-rs` grows exact trees 3 to 4 times faster than
   scikit-learn (1,000,000 rows: 8.8–9.8 s against 30.2–35.8 s); linfa-trees takes 19.6–22.8 s
   for 300,000 rows. Histograms take 0.27–0.36 s in `trees-rs` after 1.2 s of binning, and
   1.78–1.86 s in scikit-learn with binning, at the same accuracy within 0.002.
6. scikit-learn visits features in a random order and keeps the first strictly best split, so tied
   splits depend on `random_state`: an unpruned tree on breast cancer scores 0.8947 to 0.9357
   over seeds 0 to 19. `cart.py` and `trees-rs` break ties by the lowest feature index and agree
   with each other exactly.
7. `categorical_features` is new in scikit-learn 1.10 (Breiman's ordering of categories by mean
   target; up to 255 categories; with `splitter="best"` only for binary classification and
   single-output regression). `timings.py` reads the leaf count of the histogram tree through the
   private `_predictors` attribute.
