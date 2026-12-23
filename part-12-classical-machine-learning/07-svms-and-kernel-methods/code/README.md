# Chapter 12.7 — SVMs and kernel methods: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The worked example by hand: the hard margin on eight points, the soft margin for C = 0.1 to 100, a kernel SVM with k(x, z) = xz + x²z², and RBF kernel values |
| `python/svm_smo.py` | SMO from scratch (second-order working-set selection, libsvm's clipping, b from the free support vectors), checked against scikit-learn's `SVC` on breast cancer (RBF and linear) and two moons; iterations against the tolerance |
| `python/linear_svm.py` | Dual coordinate descent for the hinge and squared hinge, checked against `LinearSVC`; where the points lie relative to the margin; hinge against logistic weights; the loss table (writes `losses.csv`) |
| `python/kernels.py` | Explicit polynomial features against the kernel, how many features a kernel stands for, the RBF kernel as a series, positive semidefiniteness checks, and kernel ridge regression against scikit-learn |
| `python/practice.py` | Scaling, a C–γ grid with nested cross-validation, the validation curve over γ (writes `gamma_curve.csv`), calibration, one-vs-one on the digits, and class weights |
| `python/text_svm.py` | Linear SVMs on the movie-review polarity data (Pang and Lee, 2004): tf-idf, bigrams, the RBF kernel, logistic regression and naive Bayes; C against the margin; the heaviest words |
| `python/theory.py` | The representer theorem in numbers, the leave-one-out bound #SV/n, a margin bound, random labels, and a learning curve against a known Bayes error (writes `learning_curve.csv`) |
| `python/timings.py` | Exact RBF SVM training and prediction time for n = 1000 to 32,000 against a linear SVM and against Nyström and random Fourier features, on one thread |
| `python/export_for_rust.py` | Writes the breast-cancer split and scikit-learn's solution (`bc_*.csv`) and the synthetic data of `timings.py` (`syn_train.csv`, `syn_test.csv`) that the crates read |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv` | Chart data, and the data and reference answers for the crates (the two `syn_*.csv` files, 8 MB, are not in this repository: `export_for_rust.py` writes them) |
| `svm-rs/` | Dependency-free Rust: SMO with an LRU cache of kernel rows, the decision function, dual coordinate descent for the linear SVM, 6 tests, and timings |
| `svm-ext/` | Rust with linfa 0.9.0, linfa-svm 0.9.0 and ndarray 0.16: linfa-svm checked against scikit-learn and `svm-rs`, its shrinking option, and timings |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `fit_times.py` (writes the fit-time chart's `python/fit_times.csv`), `log.txt` and `machine.txt`; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the crates' outputs are `svm-rs.out`,
`cargo_test.out` and `svm-ext.out`, and `python/timings.out`; each timing output is a copy of
the fourth run.

**Running.** Run the Python scripts from `python/`. `text_svm.py` downloads NLTK's
`movie_reviews.zip` (about 4 MB) from raw.githubusercontent.com into `python/data/` on its first
run and checks its SHA-256; it takes about two minutes. The other scripts simulate their data
or load it from scikit-learn. Run `export_for_rust.py` before the crates. Run the crates with
`cargo run --release` from their own folders, and `cargo test --release` in `svm-rs`.

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both
crates) runs `timings.py`, `svm-rs` and `svm-ext` in turn, four rounds. Every cell is the best of
3 calls; the chapter gives ranges over the four runs (`cd runs && python ranges.py`). The machine
is a shared cloud VM with two cores, an Intel Xeon at 2.30 GHz, and one thread per program; a
cell can differ noticeably between runs, so compare within a run. Set `PYTHON` to choose the
interpreter the scripts use.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, threadpoolctl 3.8.0
and Rust 1.100.1 (edition 2024), on December 18, 2026. `ruff format --check` and `ruff check`
(ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn ships no type
stubs) pass; `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both
crates, and `cargo test` passes for svm-rs (6 tests). linfa 0.9.0 depends on ndarray 0.16,
so `svm-ext` pins it, although ndarray 0.17.2 is the newest release.

Findings that the chapter explains:

1. linfa-svm 0.9.0 panics with `shrinking(true)` ("index out of bounds", index
   18446744073709551615, which is usize::MAX) on every training set tried, n = 300, 1000 and
   4000. Its `do_shrinking` loops `for i in 0..self.nactive()`, which fixes the bound before
   the loop, while the loop body lowers the number of active variables; libsvm re-checks
   `i < active_size` on every pass. `svm-ext` shows the panic with `catch_unwind` and times
   linfa without shrinking, which is its default.
2. linfa-svm builds the full n × n kernel matrix in f64 (2 GB at n = 16,000), so its timings
   stop at 16,000; libsvm and `svm-rs` keep a bounded cache of kernel rows instead.
3. libsvm caches kernel values in single precision (`typedef float Qfloat` in svm.cpp), so a
   double-precision SMO with the same working-set rule reaches the same objective to 3 × 10⁻⁶
   and the same predictions, while single α values differ by up to 6.6 × 10⁻³. The Python and
   Rust SMO take the same 156 iterations on breast cancer; libsvm takes 164.
4. Timings (ranges over the four runs): `svm-rs` trains as fast as scikit-learn's libsvm up to
   n = 4,000, while its 200 MB cache holds every row, and about twice as slowly at 32,000
   (29.4–30.8 s against 15.8–17.3 s), where it holds 819 rows in f64 and computes 38,728 rows;
   libsvm's float cache holds twice as many, and it shrinks. linfa-svm trains 5 to 7 times more
   slowly than scikit-learn from n = 4,000 on. Both Rust crates predict 1.3 to 3 times faster
   than scikit-learn.
5. In linfa-svm, `Svm::params().gaussian_kernel(eps)` means exp(−‖x − z‖²/eps), so eps = 1/γ,
   and its default stopping tolerance is 10⁻⁷ against libsvm's 10⁻³.
6. `SVC(probability=True)` is deprecated since scikit-learn 1.9 and is removed in 1.11; the code
   calibrates with `CalibratedClassifierCV(SVC(), ensemble=False)`. `LinearSVC` visits the
   points in random order, so its results vary slightly between runs unless `random_state` is
   set; every script sets it except `export_for_rust.py`, whose reference weights the saved
   crate outputs were checked against.
