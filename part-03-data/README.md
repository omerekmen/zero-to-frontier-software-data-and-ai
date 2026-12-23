# Part III: Data

[Contents](../README.md) · [Roadmap](../ROADMAP.md)

Part III is about the material every model is made from. Every later part of this guide inherits whatever this part gets wrong: a model trained on leaked, biased or badly cleaned data is wrong in ways no algorithm can repair, and on real projects finding, cleaning and preparing data usually takes more of the time than modelling. The nine chapters go from what data is, through getting, cleaning, exploring and transforming it, to the two decisions that most often make reported results untrue, how the data is split and how it is labelled, and end with data at company scale and with the responsibilities that come with holding it.

Part II taught the tools: Polars, pandas, NumPy, and the validation rules of chapter [2.11](../part-02-programming-and-tools/11-software-engineering-for-ml.md). Part III uses those tools to answer the questions the tools cannot answer by themselves: why a value is missing and what filling it in does to a model, which rows describe the same thing, what a feature can know at prediction time, and which split gives an honest estimate.

## Chapters

| Ch | Chapter | What it covers | Levels | Status |
| --- | --- | --- | --- | --- |
| 3.1 | [What data is](01-what-data-is.md) | Tabular, text, image, audio, time series and graph data; structured and unstructured; how each becomes numbers | L1–L2 | In review |
| 3.2 | [Getting and storing data](02-getting-and-storing-data.md) | Files (CSV, Parquet, JSON), SQL from basics to window functions with DuckDB, APIs | L1–L3 | In review |
| 3.3 | [Cleaning data](03-cleaning-data.md) | Missing values, outliers, duplicates, inconsistent labels | L2–L3 | In review |
| 3.4 | [Exploratory data analysis](04-exploratory-data-analysis.md) | Summary statistics, distributions, correlations, visual exploration | L1–L3 | In review |
| 3.5 | [Feature engineering](05-feature-engineering.md) | Scaling, encoding, text and date features, feature selection | L2–L4 | In review |
| 3.6 | [Splitting and validation](06-splitting-and-validation.md) | Train, validation and test sets, cross-validation, time-based splits, data leakage | L2–L4 | In review |
| 3.7 | [Labeling and annotation](07-labeling-and-annotation.md) | Labeling workflows, label quality, weak supervision, synthetic data | L2–L5 | In review |
| 3.8 | [Data at scale](08-data-at-scale.md) | Pipelines, warehouses and lakehouses, batch and streaming, data quality checks | L3–L5 | In review |
| 3.9 | [Data responsibility](09-data-responsibility.md) | Sampling bias, privacy, anonymization, licensing and consent | L1–L5 | In review |

## How to read this part

Each chapter is written in layers marked by level, from L1 (no background) to L5 (architect), and opens with a level map that says which layers to read. L1 and L2 readers can take the first layers of each chapter and stop; experienced readers can skip to the layers marked for them. Within a layer, every program is shown in full, followed by its saved output and a section headed **Reading it.** that explains what the output shows. Each chapter ends with a summary, a cheat sheet, exercises at three levels with answer sketches checked by a program, interview questions and further reading.

The part assumes the tools of Part II: Python, NumPy and Polars from chapters [2.2](../part-02-programming-and-tools/02-python-for-ml.md) to [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md), plots from chapter [2.5](../part-02-programming-and-tools/05-visualization.md), and Rust from chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md) for the Rust layers. From Part I it uses descriptive statistics and distributions (probability and statistics chapters) and, in the feature chapters, vectors and norms. Where a chapter needs more, its prerequisites line says so.

## Datasets

One generated dataset runs through the whole part, so that each chapter can build on the last; real public datasets appear where generated data would hide the problem being taught, such as values that are missing for a reason, or a real seasonal pattern.

| Dataset | What it is | Size | Source and licence |
| --- | --- | --- | --- |
| Rides | Generated taxi rides in five cities, 1 January to 31 March 2026: city, start time, distance, duration, fare, payment and a rating that is missing for about 15% of rides. The same file as Part II. | 1,000,000 rows, 8 columns | Written by `make_rides.py` with seed 42; generated, so no licence applies |
| Palmer penguins | Measurements of three penguin species on three islands of the Palmer Archipelago, Antarctica, with some values missing | 344 rows, 7 columns | Horst, Hill and Gorman (2020), palmerpenguins R package, doi 10.5281/zenodo.3960218; CC0 (no rights reserved) |
| Airline passengers | Monthly totals of international airline passengers, in thousands, January 1949 to December 1960: a real series with both a trend and a yearly pattern | 144 months | Box, Jenkins and Reinsel, *Time Series Analysis: Forecasting and Control*, Series G |
| Anscombe's quartet | Four small datasets with identical means, variances, correlations and fitted lines, and very different shapes | 4 × 11 points | Anscombe (1973), The American Statistician 27(1), 17–21 |
| Digits | Grey 8 × 8 images of handwritten digits, pixel values 0 to 16 | 1,797 images | A copy of the test set of the UCI optical digits dataset, bundled with scikit-learn as `load_digits` |
| Karate club | Friendships between members of a university karate club | 34 members, 78 friendships | Zachary (1977), *Journal of Anthropological Research* 33, 452–473; bundled with NetworkX as `karate_club_graph` |
| Tone | One second of a 440 Hz tone, written as a 16-bit WAV file | 8,000 samples | Generated in chapter [3.1](01-what-data-is.md) |
| Dirty rides | 200,000 rides with injected label, value, duplicate and missing-value problems, and an answer key recording every one | 203,067 rows | Generated in chapter [3.3](03-cleaning-data.md) from the rides |

The penguins, passenger and Anscombe files come from the seaborn-data repository on GitHub. The script `get_data.py` downloads all three and prints a checksum of each, so you can confirm you have the same files as the outputs in this part: penguins `e07636bd8af74260`, passengers `237d834127d9c635`, Anscombe `a0c1f636aa034710` (the first 16 hex digits of SHA-256). `make_rides.py` writes `rides.csv`, `rides.parquet` and `cities.csv` in about five seconds. Digits and the karate club need no download, because they ship inside the libraries.

## Code for this part

Every program in Part III is in the folder [`code`](code/). It holds a README, the folder `python/` with 62 scripts and modules, each next to its saved output (`.out`), and the folder `rust/` with nine crates, `ch3_1` to `ch3_9`, one per chapter, each with its saved output. The chapters quote these files in full, and every number in the text comes from one of the saved outputs or, for timings, from four runs of the same program. The generated data is not there, because the scripts rebuild it: about 1.5 GB once every chapter has run.

### Versions

| Tool | Version |
| --- | --- |
| Python | 3.15.2, with Polars 2.2.0, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0, statsmodels 0.15.0, DuckDB 2.0.1, PyArrow 26.0.1 and NetworkX 3.7 |
| Rust | 1.100.1, edition 2024. The crates for 3.1 to 3.4 pin their dependencies in `Cargo.lock`; the crates for 3.5 to 3.9 use none |
| Checks | ruff 0.17.7 and mypy 2.4.1, with the types-networkx stubs |

### Running it

1. In `python/`, run `make_rides.py` (the rides dataset, seed 42, about five seconds) and `get_data.py` (the penguins, passengers and Anscombe files, with their checksums).
2. Run a chapter's scripts in the order the chapter shows them. Seven scripts write files that later scripts or a Rust crate read, such as `ch3_3_make_dirty.py` and `ch3_8_streaming.py`; the README lists them.
3. Run each Rust program from its crate's folder with `cargo run --release`, and its tests with `cargo test --release`. The programs read the files the Python scripts wrote under `python/data/`.
4. Run a chapter's exercise check (`ch3_N_exercise_check.py`) last: it reuses the layer scripts and compares the Rust results with Python's.

Timings were measured on a two-core Linux virtual machine with 7 GB of memory, so expect other absolute numbers on your machine and similar ratios. Every random step fixes its seed, so everything except timings reproduces exactly with the versions above.

### Checks before release

- `ruff format --check`, `ruff check` and `mypy`, run inside `python/`: no findings in the 62 files.
- `cargo fmt --check`, `cargo clippy` and `cargo test` in every crate: no warnings, and all 20 tests pass.
- Every program listing in the nine chapters was compared with the files in the bundle and is identical. A few long outputs are shortened in the text, which says so where it happens.

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
