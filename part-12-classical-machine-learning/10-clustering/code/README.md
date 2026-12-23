# Chapter 12.10 — Clustering: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The penguins (package palmerpenguins, CC0; in this repository) and the earthquakes near Fiji (R's data set `quakes`; downloaded on first use), both checked by their SHA-256 |
| `python/worked_example.py` | The worked example: seven points on a line, clustered with k-means, one round of EM, four linkages and DBSCAN |
| `python/kmeans.py` | Lloyd's algorithm with random, k-means++ and greedy k-means++ starts from scratch, against scikit-learn |
| `python/mixture.py` | EM for Gaussian mixtures with full covariances from scratch, against scikit-learn; k-means as the limit of small variances |
| `python/hierarchy.py` | Four linkages with the nearest-neighbour chain from scratch, against SciPy |
| `python/density.py` | DBSCAN and HDBSCAN from scratch, against scikit-learn; the effect of the order of the rows |
| `python/shapes.py` | Three toy data sets, each clustered in four ways (writes `shapes.csv` and `shapes_scores.csv`) |
| `python/choosing.py` | The effect of scaling, and five criteria for the number of clusters, on the penguins |
| `python/earthquakes.py` | DBSCAN against methods that need a number of clusters, on the earthquakes (writes `earthquakes.csv`) |
| `python/segments.py` | Segments of 3,146 aircraft: stability, names, refits with matched numbers |
| `python/seeding.py` | 25 groups on a grid: how often each kind of start finds them, and the bounds |
| `python/em_rate.py` | The speed of EM, predicted from the missing information and measured |
| `python/consistency.py` | Kleinberg's consistency property fails for k-means on seven points |
| `python/high_dimension.py` | Two groups among more and more useless features (writes `high_dimension.csv` and `high_dimension_curve.csv`) |
| `python/double_dipping.py` | t-tests between clusters of pure noise, and selective p-values by Monte Carlo |
| `python/timings.py` | k-means on 200,000 points, five methods from 1,000 to 1,000,000 points, neighbour search from 2 to 32 features, the size of DBSCAN's lists |
| `python/hdbscan_libraries.py` | Three implementations of HDBSCAN on the same points; needs Python 3.14 (see below) |
| `python/emeans.py` | e-means, the mini-batch k-means of FAISS 1.16, against Lloyd's algorithm on the points of `timings.py`, five seeds |
| `python/export_for_rust.py` | Writes the data and the reference answers that the crates read |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv` | Chart data, and data and reference answers for the crates (not in this repository: `*.f64`, 50 MB, which `export_for_rust.py` writes, and `earthquakes.csv`, which `earthquakes.py` writes) |
| `clusters-rs/` | Dependency-free Rust: k-means with Hamerly's bounds on several threads, DBSCAN on a k-d tree, the nearest-neighbour chain for four linkages, Ward's linkage from the means, a spanning tree; 7 tests, and timings |
| `clusters-ext/` | Rust with linfa-clustering 0.9.0, petal-clustering 0.14.0, hdbscan 0.12.0 and kodama 0.3.0 checked against `clusters-rs`, scikit-learn and SciPy |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `fit_times.py` (writes the time chart's `python/fit_times.csv`), `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crates' outputs are `clusters-rs.out`,
`cargo_test.out` and `clusters-ext.out`. The outputs of the timed programs are copies of the
fourth run.

**Running.** Run the Python scripts from `python/`, and `export_for_rust.py` before the crates.
`data.py` downloads `quakes.csv` (28 kB) from GitHub on first use; everything else comes from
scikit-learn, from the package nycflights13 0.0.3 (CC0; its files are read directly, because its
loader needs `pkg_resources`, which setuptools has dropped) or from a generator. Run the crates
with `cargo run --release` from their own folders, and `cargo test --release` in `clusters-rs`.

**hdbscan** 0.8.44 has no wheels for Python 3.15 yet, so `hdbscan_libraries.py` runs on Python
3.14; everything else runs on 3.15.

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both crates)
runs `timings.py`, `hdbscan_libraries.py`, `clusters-rs` and `clusters-ext` in turn, four rounds,
about 25 minutes. Each number is one call; the chapter gives ranges over the four runs
(`cd runs && python ranges.py`). The machine is a shared cloud VM with two cores, an Intel Xeon
at 2.10 GHz and 8 GB of memory; the libraries use both cores where they can. A number can differ
noticeably between runs, so compare within a run. Set `PYTHON` and `PYTHON314` to choose the
interpreters. `emeans.py` is not part of `run_all.sh`; it reports ranges over its five seeds.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, scikit-learn 1.10.0 and
faiss-cpu 1.16.1; with Python 3.14.6, scikit-learn 1.10.0, hdbscan 0.8.44 and fast_hdbscan
0.3.4; and with Rust 1.100.1 (edition 2024), on December 22, 2026. `ruff format --check` and
`ruff check` (ruff 0.17.8, run from `python/`) and `mypy --ignore-missing-imports` (mypy 2.5.0)
pass; `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both crates,
and `cargo test` passes for clusters-rs (7 tests). linfa 0.9.0 depends on ndarray 0.16 and
petal-clustering 0.14.0 on 0.17, so `clusters-ext` uses both.

Findings that the chapter explains:

1. The scripts and `clusters-rs` give the same clusters as scikit-learn and SciPy from the same
   start: k-means on the digits and the penguins, mixtures to 2e-16, four linkages, DBSCAN.
2. HDBSCAN depends on the order of the rows, because mutual reachability distances tie: on the
   earthquakes with clusters of at least 5 points, scikit-learn agrees with itself only to an
   adjusted Rand index of 0.942 after shuffling. petal-clustering merges ties at once and gives
   the same answer for every order.
3. The Python package hdbscan builds an approximate spanning tree by default. On 30,000 points
   that changes the answer (adjusted Rand index 0.667 with scikit-learn);
   `approx_min_span_tree=False` gives scikit-learn's answer exactly. fast_hdbscan gives it too, up
   to ties. In both packages `min_samples` does not count the point itself; in scikit-learn it does.
4. On the penguins, five criteria for the number of clusters choose 2, 2, 2, 3 and 5; the
   agreement with species and sex is highest at 6.
5. The silhouette prefers the wrong clustering of the earthquakes: 0.49 for k-means, 0.34 for the
   zones that DBSCAN finds.
6. The speed of EM is the largest share of missing information, to four digits.
7. Among 400 points and 400 features, k-means with 20 starts makes 29.9% errors; started from the
   first principal component it makes 15.1%.
8. linfa-clustering 0.9.0: with several runs of Lloyd's algorithm, `KMeans::cluster_count()`
   belongs to the last run, not to the best one that the model keeps (19 of 20 seeds on the
   digits). `n_runs` of `GaussianMixtureModel` does not restart: every run continues the first, so
   10 runs find the good solution for exactly the same 15 of 20 seeds as one run.
9. petal-clustering 0.14.0 drops a DBSCAN cluster that is left with fewer than `min_samples`
   points after an earlier cluster has taken its border points: some core points become noise.
10. Ward's linkage needs no table of distances: from the means, `clusters-rs` clusters 100,000
    points in the plane in about a minute and a few megabytes, where the table would take 40 GB.
11. e-means (FAISS 1.16.1) with 5 passes ends below every complete run of Lloyd's algorithm on
    200,000 points: Lloyd is 1.9 to 3.0% higher with 64 centres and 0.20 to 0.27% higher with
    1,000, where it needs 27 to 49 seconds against 2.5 to 3.7.
