# Chapter 12.11 — Dimensionality reduction: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The data, downloaded on first use and checked by their SHA-256: 70,000 pictures of clothes (Fashion-MNIST, 31 MB, MIT licence) and SciPy's electrocardiogram (record 208 of the MIT-BIH Arrhythmia Database); the digits come with scikit-learn |
| `python/worked_example.py` | The worked example: two coins heard by two microphones, un-mixed with PCA and ICA; one step of t-SNE and the weights of UMAP for three points |
| `python/pca.py` | PCA from the singular value decomposition, its probabilistic form, classical scaling and kernel PCA from scratch, against scikit-learn |
| `python/ica.py` | Whitening and FastICA from scratch, against scikit-learn |
| `python/tsne.py` | t-SNE with exact affinities and the exact gradient from scratch, against scikit-learn from the same start |
| `python/umap_scratch.py` | UMAP from scratch: the weighted neighbour graph, a spectral start, the layout by sampling; against umap-learn 0.6 |
| `python/maps.py` | The digits by six methods, and four measures of what a map keeps (writes `digits_maps.csv`) |
| `python/components.py` | Six rules for the number of components, on data with five known ones and on three real data sets |
| `python/before_a_model.py` | Fewer features before nearest neighbours and logistic regression; discriminant directions; a case where the variance misleads (writes `before_a_model.csv`) |
| `python/heartbeat.py` | A heartbeat, the hum of the mains and the breath on three electrodes, taken apart again (writes `heartbeat.csv`) |
| `python/reading_maps.py` | Distances, sizes and noise on maps when the truth is known; clustering on a map with a shuffled copy as control (writes `reading_maps.csv`) |
| `python/settings.py` | The perplexity of t-SNE, the neighbours and `min_dist` of UMAP |
| `python/spiked.py` | When the first component is real: simulation against random matrix theory (writes `spiked.csv` and `spiked_curve.csv`) |
| `python/identifiability.py` | The error of FastICA for sources closer and closer to normal, and the kurtosis of mixtures |
| `python/flat_maps.py` | Distances and neighbours that no flat map can keep |
| `python/same_map.py` | A constant added to all squared distances: the same map from groups that hardly differ |
| `python/start_matters.py` | The arrangement of groups by the start of t-SNE and UMAP |
| `python/spectrum.py` | From t-SNE to Laplacian eigenmaps by the strength of the attraction |
| `python/new_points.py` | Maps of 60,000 pictures, and 10,000 new ones placed on them |
| `python/sample_size.py` | How many rows PCA needs |
| `python/drift.py` | The part of a picture outside the plane of the components, as an alarm that needs no labels |
| `python/timings.py` | PCA solvers, five map makers from 1,000 to 70,000 points, and the time to place new points |
| `python/export_for_rust.py` | Writes the data and the reference answers that the crates read |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv` | Chart data, and data and reference answers for the crates (not in this repository: `clothes.f32`, 220 MB, and `clothes50.f32`, 14 MB, which `export_for_rust.py` writes) |
| `reduce-rs/` | Dependency-free Rust: PCA from the covariance matrix on several threads and subspace iteration, FastICA, t-SNE with a Barnes–Hut tree; 7 tests, and timings |
| `reduce-ext/` | Rust with linfa-reduction, linfa-ica and linfa-tsne 0.9.0, bhtsne 0.7.14 and manifolds-rs 0.13.0 on the same data; `src/bin/learning_rate.rs` shows why the maps of bhtsne keep few neighbours, and the repair |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `fit_times.py` (writes the time chart's `python/fit_times.csv`), `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crates' outputs are `reduce-rs.out`,
`cargo_test.out`, `reduce-ext.out` and `learning_rate.out`. The outputs of the timed programs are
copies of the fourth run.

**Running.** `pip install numpy scipy pandas scikit-learn umap-learn openTSNE pacmap numba`. Run
the Python scripts from `python/`, and `export_for_rust.py` before the crates. `data.py`
downloads its files from GitHub on first use. Run the crates with `cargo run --release` from
their own folders, `cargo test --release` in `reduce-rs`, and
`cargo run --release --bin learning_rate` in `reduce-ext` (about 7 minutes).

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both crates)
runs `timings.py`, `before_a_model.py`, `reduce-rs` and `reduce-ext` in turn, four rounds, about
85 minutes. Each number is one call; the chapter gives ranges over the four runs
(`cd runs && python ranges.py`). The machine is a shared cloud VM with two cores, an Intel Xeon
at 2.10 GHz and 8 GB of memory; the libraries use both cores where they can. A number can differ
noticeably between runs, so compare within a run. `log.txt` shows two starts: other work had
disturbed the first attempt at round 2, so it was stopped, and rounds 2 to 4 and the first run of
`reduce-rs` were repeated on a quiet machine. Set `PYTHON` to choose the interpreter.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, scikit-learn 1.10.0,
umap-learn 0.6.1, openTSNE 1.0.4 (built from source), pacmap 0.9.1 and numba 0.68.1, and with
Rust 1.100.1 (edition 2024), on December 22, 2026. `ruff format --check` and `ruff check` (ruff
0.17.8, run from `python/`) and `mypy --ignore-missing-imports` (mypy 2.5.0) pass;
`cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both crates, and
`cargo test` passes for reduce-rs (7 tests). petal-decomposition 0.9.0 needs a LAPACK library and
umap-rs 0.4.5 cannot be built together with linfa 0.9.0, so neither is used.

Findings that the chapter explains:

1. The scripts give scikit-learn's numbers: the scores of PCA to 3e-13, the sources of FastICA to
   1e-14, a t-SNE divergence of 0.6812 against 0.6813. The graph of UMAP has umap-learn's weights
   to 2e-6. `reduce-rs` agrees to 1e-10 (PCA) and 1e-8 (FastICA).
2. The rule "90% of the variance" never finds five known components (it says 22 or 26). Shuffling
   the columns (Horn) is right most often, 80%, when the noise differs between the features.
3. On 70,000 pictures of clothes, five nearest neighbours are better with 200 components than with
   all 784 pixels: 0.862 against 0.855 on the test pictures.
4. ICA takes a heartbeat out of three mixed signals with a correlation of 0.997, PCA with 0.835.
5. A distance or a width that is five times as large as another looks the same on the maps of
   t-SNE and UMAP (ratio 1.0). In pure noise, HDBSCAN finds 2 to 30 clusters of at least 10 points
   on the maps, and none in the 50 features.
6. The first component follows random matrix theory: with 400 points and 400 features, an extra
   variance of 2 gives a squared cosine of 0.505 with the true direction (theory 0.500).
7. A constant added to all squared distances does not change a t-SNE map, while the silhouette of
   the digits falls from 0.163 to 0.022 in the data.
8. The start decides where groups land: rank correlation with the true arrangement -0.05 from a
   random start and 0.43 from PCA with t-SNE, 0.02 and 0.96 with UMAP.
9. umap-learn 0.6 holds two pipelines. The new one (`compatibility_layout=False`) maps 70,000
   pictures in 4.1 to 6.0 s, the one of 0.5 in 33 to 41 s. It keeps fewer neighbours of the digits
   (0.451 against 0.493) and arranges groups better (0.82 against 0.32).
10. bhtsne 0.7.14 stops too early. Its automatic learning rate, n / 48, is scikit-learn's formula,
    made for a gradient with the factor 4 that the crate's gradient lacks. With `learning_rate(n)`
    a map of 70,000 pictures keeps 0.365 of the neighbours instead of 0.150.
11. The distance to the plane of 50 components is an alarm without labels: a kind of clothes that
    was not in the training data raises it for every batch of 100 pictures, but only for 9.2% of
    single pictures.
