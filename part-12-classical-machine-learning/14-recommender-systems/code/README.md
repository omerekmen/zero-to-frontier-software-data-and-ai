# Chapter 12.14 — Recommender systems: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The data, downloaded on first use and checked by their SHA-256: goodbooks-10k, six million ratings of 10,000 books. Run it to see what they look like |
| `python/lists.py` | Lists of ten from scores, NDCG, and three ways to hide ratings: at random, the last of each reader, everything after one moment |
| `python/worked_example.py` | The six problems of the worked example |
| `python/first_picture.py` | The map of books (writes `first_picture.csv`) |
| `python/stars.py` | Predicting stars: offsets, then vectors for what they leave over |
| `python/neighbours.py` | Books that share readers |
| `python/choices.py` | Matrix factorization for choices (implicit ALS) |
| `python/ease.py` | Item regression (EASE) |
| `python/ranker.py` | The gradient of LambdaRank for XGBoost |
| `python/checks.py` | The models from scratch against scikit-learn and LensKit |
| `python/predict_stars.py` | How well stars can be predicted, and which books have the highest offsets |
| `python/three_tests.py` | Six models in three tests (writes `three_tests.csv`) |
| `python/next_books.py` | The regression from the past to the period that follows |
| `python/details.py` | Which details of this regression matter |
| `python/example.py` | Lists for three invented readers, and lists with less of what everybody reads |
| `python/features.py` | What a ranker may know about a reader and a book at one moment |
| `python/two_stages.py` | A fast model picks 100 books, boosted trees order them; what a careless test promises |
| `python/new_readers.py` | How many books of a reader must be known (writes `new_readers.csv`) |
| `python/new_books.py` | Whom to tell of a book that nobody has read yet |
| `python/feedback_loop.py` | A simulated system that learns from its own lists (writes `feedback_loop.csv`) |
| `python/one_minimum.py` | Factorizations from ten starts against the convex problem behind them |
| `python/completion.py` | How many entries of a matrix of rank 3 are enough (writes `completion.csv`) |
| `python/sampled.py` | Ranking a liked book among 100 random ones (writes `sampled.csv`) |
| `python/clicks.py` | Learning an order from clicks, with and without a correction (writes `clicks.csv`) |
| `python/greedy.py` | Always showing the best so far |
| `python/every_pair.py` | Four numbers per book, and every pair as somebody's best two |
| `python/aging.py` | How quickly weights get old (writes `aging.csv`) |
| `python/codes.py` | Semantic IDs in small: a book as three codes |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/timings.py` | What training and serving cost, from scratch and with LensKit |
| `python/timings_implicit.py` | The same with implicit (Python 3.14) |
| `recommend-rs/` | Dependency-free Rust: neighbours, matrix factorization and search in a large catalogue, on several threads; 10 tests, and timings |
| `recommend-ext/` | Rust with discorec 0.3.0 and hnsw_rs 0.3.5 on the same data |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crates' outputs are
`recommend-rs/recommend-rs.out`, `recommend-rs/cargo_test.out` and
`recommend-ext/recommend-ext.out`. The outputs of the timed programs are copies of the fourth run.

**Data.** goodbooks-10k by Zygmunt Zając, https://github.com/zygmuntz/goodbooks-10k, licence
CC BY-SA 4.0. The files are not in this repository. The `.csv` files that the scripts write are
results computed from them, so the same licence applies to `first_picture.csv`, which lists titles
of books.

**Running.** `pip install numpy scipy pandas scikit-learn xgboost-cpu lenskit threadpoolctl` for
Python 3.15; for Python 3.14 `pip install implicit pandas` (implicit 0.7.3 has no build for 3.15).
Run the Python scripts from `python/`. `data.py` downloads its files (90 MB) from GitHub on first
use. Only `timings_implicit.py` needs Python 3.14. A machine with 8 GB of memory is enough if the
scripts run one after the other. The slow ones on two cores are `two_stages.py`, `three_tests.py`
(about seven minutes each), `completion.py`, `aging.py`, `new_readers.py`, `details.py` and
`exercises_check.py` (three to five minutes each).

Run the crates with `cargo run --release` from their own folders, after `data.py` has downloaded the
ratings, and `cargo test --release` in `recommend-rs` (`cargo_test.out` was saved with
`-- --test-threads=1`, which keeps the order of the tests). `.cargo/config.toml` lets the compiler
use the vector instructions of the machine on which it runs.

**Timings.** `run_all.sh` (after `cargo build --release` in both crates) runs `timings.py`,
`timings_implicit.py`, `recommend-rs` and `recommend-ext` in turn, four rounds, about 35 minutes.
Both crates were run four times again afterwards: recommend-rs, because one more measurement had been
added, and recommend-ext, because a package that was only a few days old had been taken out (`runs/log.txt`). The chapter gives ranges over the four runs (`cd runs && python ranges.py`). The
machine is a shared cloud VM with two cores, an Intel Xeon at 2.30 GHz with AVX-512, and 8 GB of
memory. A number can differ noticeably between runs, so compare within a run. Set `PYTHON` and
`PYTHON314` to choose the interpreters.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, scikit-learn 1.10.0, xgboost
3.5.0, lenskit 2026.6.0 and threadpoolctl 3.8.0; with Python 3.14.6 and implicit 0.7.3; and with
Rust 1.100.1 (edition 2024), on December 23, 2026. `ruff format --check` and `ruff check` (ruff
0.17.8, run from `python/`) and `mypy --ignore-missing-imports` (mypy 2.5.0) pass; `cargo fmt
--check` and `cargo clippy --all-targets -- -D warnings` pass for both crates, and `cargo test`
passes for recommend-rs (10 tests).

Findings that the chapter explains:

1. With ratings hidden at random, item regression has an NDCG of 0.3346 and the bestsellers of all
   time 0.0572. With everything after one moment hidden, it has 0.0504, and the bestsellers of the
   last 1% of the ratings 0.0611.
2. For 74% of the hits in the random test, a later book of the same author was already known.
3. The same kind of regression, asked for the books of the next period, reaches 0.1235.
4. Without the constant that says what everybody reads, it still has 0.1205 and shows 2,630 instead
   of 1,190 different books.
5. Boosted trees over 100 candidates reach 0.1417 to 0.1451. Without the features of author and
   series they gain nothing. A test on other readers in the same weeks promises a gain of 27%, the
   weeks after bring 15%.
6. With three known books, a list has come a fifth of the way from knowing nothing to knowing all.
7. For a new book, similar books and the author find 29.6% of the later readers among 1,000 of
   52,299; chance finds 1.9%.
8. A simulated system that learns only from what was picked stops at 24.3% good suggestions; with a
   record of what was shown it reaches 58.8%.
9. An order learned from clicks stays at an NDCG of 0.92, for a thousand visits as for a million.
   Divided by the chance of a look, it reaches 0.999.
10. Ranked among 100 random books, matrix factorization comes first; among all books, the regression
    for the next period is more than twice as good.
11. Weights that have missed the last 1% of the ratings are 6% worse, those that have missed a tenth
    29%.
12. On two threads, recommend-rs factorizes 5.4 million ratings with 64 numbers per vector in 9 to
    11 seconds, NumPy in 30 to 32, LensKit in 18 to 20, and implicit with conjugate gradients in 5
    to 7. It finds the best ten of a million books in 18 to 25 ms, and in 2 to 3 ms per reader if
    100 readers are served at once.
