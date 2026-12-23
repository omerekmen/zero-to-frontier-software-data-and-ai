# Part III — Data: the code

Every program, script and saved output behind Part III of the guide (chapters 3.1 to 3.9).
Each chapter's text quotes these files in full; the numbers in the text come from the saved outputs here,
and timings quoted as ranges come from four runs of the same program.

## Layout

| Directory | What it holds |
| --- | --- |
| `python/` | One script per layer, `ch3_N_<topic>.py`, with its saved output next to it (`.out`), and each chapter's exercise checks (`ch3_N_exercise_check.py`) |
| `python/make_rides.py` | Writes the generated rides dataset used throughout the part (seed 42, the same file as Part II) |
| `python/get_data.py` | Downloads the penguins, airline passengers and Anscombe files and prints their checksums |
| `python/ch3_7_comments.py` | Module: the ride comments shared by the chapter 3.7 scripts |
| `python/ch3_8_table.py` | Module: the small table format of chapter 3.8, also used in chapter 3.9 |
| `rust/ch3_1/` to `rust/ch3_9/` | One Rust crate per chapter: a library with tests and a `main` that reads files written by the Python scripts; `main.out` is the saved output (`text.out` and `wav.out` for the two programs of `ch3_1`), and `test.out` the saved test run where there is one |

Not included, because they are generated or large: `python/data/` (about 1.5 GB once every chapter has
run), every `target/` directory, caches and virtual environments.

| Chapter | Python scripts (in the order of the chapter) | Rust crate |
| --- | --- | --- |
| 3.1 What data is | `columns`, `arrays`, `memory`, `text` | `ch3_1`: WAV parsing, Unicode text (crates `unicode-normalization`, `unicode-segmentation`) |
| 3.2 Getting and storing data | `files`, `sql_basics`, `sql_windows`, `api`, `storage` | `ch3_2`: reading Parquet with `arrow` and `parquet` |
| 3.3 Cleaning data | `make_dirty`, `labels`, `duplicates`, `outliers`, `missing`, `pipeline` | `ch3_3`: the cleaning pipeline (`csv`, `serde`, `jiff`) |
| 3.4 Exploratory data analysis | `first_look`, `distributions`, `relationships`, `discipline` | `ch3_4`: one-pass statistics over the rides CSV (`csv`) |
| 3.5 Feature engineering | `scaling`, `encoding`, `dates`, `text`, `selection`, `many_categories` | `ch3_5`: MurmurHash3 feature hashing, no external crates |
| 3.6 Splitting and validation | `holdout`, `cv`, `time_groups`, `leakage`, `nested`, `hash_split` | `ch3_6`: hash-based splits (path dependency on `ch3_5`) |
| 3.7 Labeling and annotation | `noise`, `agreement`, `label_errors`, `weak`, `active`, `synthetic` | `ch3_7`: Fleiss' kappa and Dawid-Skene |
| 3.8 Data at scale | `pipeline`, `bigger`, `lakehouse` (with `table`), `streaming`, `quality`, `point_in_time` | `ch3_8`: event-time windows with a watermark |
| 3.9 Data responsibility | `sampling`, `uniqueness`, `pseudonyms`, `privacy`, `deletion`, `membership` | `ch3_9`: SHA-256 from FIPS 180-4 and a search over phone numbers |

Every script name above is prefixed with `ch3_N_` in `python/`.

## Versions used

- Python 3.15.2 with Polars 2.2.0, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0,
  statsmodels 0.15.0, DuckDB 2.0.1, PyArrow 26.0.1 and NetworkX 3.7; ruff 0.17.7 and mypy 2.4.1, with
  the types-networkx stubs, for the checks. Rechecked on December 12, 2026.
- Rust 1.100.1 (edition 2024). Crates 3.5 to 3.9 use no external crates; the others pin theirs in
  `Cargo.lock`.

## Running it

Run the Python scripts from `python/`. Create the shared data first:

```bash
cd python
python make_rides.py             # data/rides.csv, data/rides.parquet, data/cities.csv (about 5 s)
python get_data.py               # data/penguins.csv, data/flights.csv, data/anscombe.csv
```

Some scripts write files that later scripts or a Rust crate read, so run them first:

| Script | Writes | Read by |
| --- | --- | --- |
| `ch3_2_storage.py` | `data/rides_sorted_by_city.parquet` and other storage layouts | `rust/ch3_2` |
| `ch3_3_make_dirty.py` | `data/dirty_rides.csv`, `data/dirty_truth.parquet`, `data/dirty_copies.parquet` | the other 3.3 scripts, `rust/ch3_3` |
| `ch3_3_pipeline.py` | `data/clean_rides.parquet`, `data/clean_report.json` | `rust/ch3_3`, the 3.3 exercise check |
| `ch3_7_agreement.py` | `data/labels_5.csv`, `data/ds_python.csv` | `rust/ch3_7`, the 3.7 exercise check |
| `ch3_8_streaming.py` | `data/events.csv` | `rust/ch3_8` |
| `ch3_8_bigger.py` | `data/big/` (ten million rides, about 1 GB) | the 3.8 exercise check |
| `ch3_9_pseudonyms.py` | `data/phone_hashes.txt`, `data/phones.txt` | `rust/ch3_9`, the 3.9 exercise check |

Rust programs run from their crate's directory and write their results next to the Python data, for
example:

```bash
cd rust/ch3_8
cargo run --release              # reads ../../python/data/events.csv
cargo test --release
```

Each exercise check imports the layer scripts it needs (running them again, without their printing)
and compares the Rust results with Python's where a chapter has both, so run it after the chapter's
scripts and crate.

## Checks run before release

- `ruff format --check .`, `ruff check .` and `mypy .`, run inside `python/`: clean (62 files). Run
  them from that folder, so that the shared modules (`ch3_7_comments`, `ch3_8_table`) sort as local
  imports.
- `cargo fmt --check`, `cargo clippy --release --all-targets -- -D warnings` and `cargo test --release` in every crate:
  no warnings, all tests pass (ch3_1: 3, ch3_2: 2, ch3_3: 2, ch3_4: 3, ch3_5 to ch3_9: 2 each; 20 in all).
- Every program listing in the nine chapter documents was compared with these files and found
  identical. Output listings match the saved outputs too, with four kinds of exception: a few long
  outputs are shortened in the text, which says so (a repeated SQL query, a wide summary table); Rust
  outputs in the text are followed by the test run; the documents drop trailing spaces and a carriage
  return inside one table cell; and they store text in Unicode NFC, so the two outputs that print a
  decomposed accent (3.1 layer 2, 3.3 labels) show it composed.

Timings in the saved outputs are from a two-core Linux virtual machine with 7 GB of memory; expect
different absolute numbers on other machines, and similar ratios. Results that use random numbers fix
their seeds, so everything except timings should reproduce exactly with the versions above.
