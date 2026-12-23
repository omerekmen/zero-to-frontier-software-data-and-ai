# Chapter 12.6 — k-NN and naive Bayes: code

| Path | What it holds |
| --- | --- |
| `python/worked_example.py` | The worked example by hand: 3-NN on six fruits with and without scaling, Gaussian naive Bayes on the same fruits, multinomial naive Bayes on five short messages, and why products of probabilities underflow |
| `python/knn.py` | k-NN from scratch, checked against scikit-learn in 18 settings; error against k on a problem with a known Bayes error (0.1623), k chosen by cross-validation; feature scaling on the wine data (writes `knn_k.csv`) |
| `python/naive_bayes.py` | Gaussian, multinomial and Bernoulli naive Bayes from scratch, checked against scikit-learn; `var_smoothing` and rescaling; the smoothing parameter on the digits |
| `python/gen_vs_disc.py` | Naive Bayes against logistic regression (Ng and Jordan, 2002): learning curves on breast cancer, the digits and simulated data where the naive Bayes assumption holds and where it fails (writes `ng_jordan.csv`) |
| `python/curse.py` | Distance concentration, irrelevant features, and the Cover–Hart limit against 1-NN and k = √n on simulated data (writes `irrelevant.csv` and `cover_hart.csv`) |
| `python/practice_pipeline.py` | Choosing k inside nested cross-validation, and calibrating Gaussian naive Bayes on breast cancer |
| `python/text_nb.py` | Naive Bayes on the movie-review polarity data (Pang and Lee, 2004): event models, smoothing, the most telling words, and hubness of cosine 25-NN |
| `python/timings.py` | Exact 10-NN with brute force, k-d and ball trees for d = 2 to 64 and on a 4-D plane in 64-D, and an inverted-file index, on one thread |
| `python/export_for_rust.py` | Writes the breast-cancer and digits splits and scikit-learn's predictions and log-probabilities (`bc_*.csv`, `digits_*.csv`) that both crates read |
| `python/underflow_check.py` | Reproduces in NumPy why linfa-bayes 0.9.0 returns infinite log-probabilities on the digits |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv` | Chart data, and the data and reference answers for the crates |
| `knnnb-rs/` | Dependency-free Rust: brute force (one sum, eight sums, tiled), a k-d tree, voting, Gaussian and multinomial naive Bayes in log space, with 9 tests and timings |
| `knnnb-ext/` | Rust with linfa, linfa-bayes and linfa-nn 0.9.0 and ndarray 0.16: linfa checked against scikit-learn and `knnnb-rs`, and brute force as a matrix product |
| `run_all.sh`, `run_more.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `log.txt` and `machine.txt`; the chapter's ranges come from these |

Every script's saved output is next to it (`.out`); the crates' outputs are `knnnb-rs.out`,
`knnnb-rs-native.out` (the build for this machine's CPU), `cargo_test.out` and
`knnnb-ext.out`, each a copy of the fourth run.

**Running.** Run the Python scripts from `python/`. `text_nb.py` downloads NLTK's
`movie_reviews.zip` (about 4 MB) from raw.githubusercontent.com into `python/data/` on its first
run and checks its SHA-256; the other scripts simulate their data or load it from
scikit-learn. Run `export_for_rust.py` before the crates and before `underflow_check.py`. Run the
crates with `cargo run --release` from their own folders, and `cargo test --release` in
`knnnb-rs`.

**Timings.** `run_all.sh` (after `cargo build --release` in both crates) runs `timings.py`,
`knnnb-rs` and `knnnb-ext` in turn, four rounds. `run_more.sh` then builds `knnnb-rs` with
`-C target-cpu=native` into `knnnb-rs/target-native` and runs it and `knnnb-ext` four more
rounds; `knnnb-ext` gained the matrix-product experiment between the two sets, so its runs in
`runs/knnnb-ext/` are from the second set. Every cell is the best of 3 calls; the chapter gives
ranges over the four runs (`cd runs && python ranges.py`). The machine is a shared cloud VM with
two cores, an Intel Xeon at 2.30 GHz, and one thread per program; a cell can differ by a factor
of 2 between runs, so compare within a run. Set `PYTHON` to choose the interpreter the scripts
use.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, threadpoolctl 3.8.0
and Rust 1.100.1 (edition 2024), on December 17, 2026. `ruff format --check` and `ruff check`
(ruff 0.17.7) and `mypy --ignore-missing-imports` (mypy 2.4.1; scikit-learn ships no type
stubs) pass; `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both
crates, and `cargo test` passes for knnnb-rs (9 tests). linfa 0.9.0 depends on ndarray 0.16,
so `knnnb-ext` pins it, although ndarray 0.17.2 is the newest release.

Findings that the chapter explains:

1. linfa-bayes 0.9.0 `MultinomialNb` predicts all 540 test digits like scikit-learn, but its
   `predict_log_proba` is infinite for 538 of them: it computes log(sum(exp(jll))) without
   subtracting the maximum, and the digits' joint log-likelihoods (-1489.2 to -600.6) are below
   the -745.1 where exp() underflows to 0. `GaussianNb` matches scikit-learn to 2.3e-13.
2. linfa-nn 0.9.0 returns the right neighbours, but its linear search builds a heap of all
   100,000 points for every query (8 to 9 times slower than a simple loop), and its k-d tree,
   which wraps the kdtree 0.7 crate, is 4 to 10 times slower than the simple tree of
   `knnnb-rs` at d = 32.
3. Hand-written brute force in Rust is 4 to 5 times slower than scikit-learn's at d = 64, even
   with eight partial sums and tiling. Building for the CPU (`target-cpu=native`) narrows the
   gap; writing the distances as a matrix product with ndarray (matrixmultiply) brings Rust
   within a factor of 1.2 to 2 of scikit-learn's BLAS version, with identical answers.
4. scikit-learn's k-d and ball trees beat brute force up to d = 8 (the k-d tree) and lose by a
   factor of 64 to 81 at d = 64, but on points that lie on a 4-dimensional plane inside 64
   dimensions the k-d tree is again faster than brute force.
5. 20 Newsgroups could not be used: its download host (ndownloader.figshare.com) was not
   reachable from the test machine, so the text examples use NLTK's movie reviews instead.
