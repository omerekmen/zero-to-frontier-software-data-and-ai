# Chapter 12.15 — Anomaly detection: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The data, downloaded on first use and checked by their SHA-256 (`digests.txt`): taxis in New York, animals, geysers, penguins, 47 tables with labelled anomalies, network connections |
| `python/robust.py` | Robust z-scores, Mahalanobis distance, minimum covariance determinant |
| `python/tails.py` | One column at a time, the idea of ECOD |
| `python/neighbours.py` | Distance to the k-th neighbour, local outlier factor |
| `python/few.py` | Distance to the nearest of a few random rows |
| `python/forest.py` | Isolation forest |
| `python/oneclass.py` | One-class support vector machine |
| `python/thresholds.py` | Conformal p-values, Benjamini and Hochberg, limits beyond the data |
| `python/detectors.py` | Eight detectors with one interface |
| `python/first_picture.py` | The taxis: strange days, the storm, the hour that came twice (writes `storm.csv`, `first_picture.csv`) |
| `python/worked_example.py` | The six problems of the worked example |
| `python/animals.py` | Brains and bodies of 65 species (writes `animals.csv`) |
| `python/borders.py` | Six detectors on the eruptions of Old Faithful (writes `borders.csv`, `eruptions.csv`) |
| `python/checks.py` | The detectors against scikit-learn, SciPy and PyOD |
| `python/stream.py` | The taxis without looking ahead: 483 alarms, 7 incidents (writes `stream.csv`) |
| `python/tables.py` | Eight detectors on 47 tables (writes `tables.csv`) |
| `python/sample_size.py` | How many random rows, how many draws (writes `sample_size.csv`) |
| `python/scaling.py` | Four ways to prepare the columns |
| `python/columns.py` | One faulty column among many (writes `columns.csv`) |
| `python/reasons.py` | Why a row was flagged |
| `python/labels.py` | What 1 to 100 labelled anomalies are worth (writes `labels.csv`) |
| `python/attacks.py` | Known and new attacks on a network |
| `python/drift.py` | An old threshold on new data |
| `python/flood.py` | An attack that hides in its own crowd (writes `flood.csv`) |
| `python/fraud.py` | Card fraud with a limited number of alarms |
| `python/rare_groups.py` | Who gets flagged if a group is small |
| `python/lucky.py` | What random numbers reach with point adjustment |
| `python/depth.py` | The expected number of random cuts, against 20,000 trees |
| `python/nu.py` | The promise of the one-class machine |
| `python/promised.py` | A promise about the share of false alarms |
| `python/beyond.py` | Limits beyond the largest value |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/for_rust.py` | Data and answers for the Rust programs (writes `data/rust/`) |
| `python/timings.py` | What learning and scoring cost |
| `anomaly-rs/` | Dependency-free Rust: random rows, isolation forest, a seasonal stream, thresholds; 11 tests, and timings |
| `anomaly-ext/` | Rust with extended-isolation-forest 0.2.3, rcf3 0.6.0, petal-neighbors 0.19.0 and libsvm-rs 0.9.3 on the same data |
| `run_all.sh` | Every script once, then the four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crates' outputs are `anomaly-rs/anomaly-rs.out`,
`anomaly-rs/cargo_test.out` and `anomaly-ext/anomaly-ext.out`. For timed programs this is the fourth
of the four runs in `runs/`.

**Data.** The files are not in this repository. `nyc_taxi.csv` and its windows come from the Numenta
Anomaly Benchmark (github.com/numenta/NAB, MIT), the 47 tables from ADBench
(github.com/Minqi824/ADBench, BSD-2), the network connections from a copy of NSL-KDD
(github.com/defcom17/NSL_KDD; Tavallaee and others, 2009), and the animals, geysers and penguins from
github.com/vincentarelbundock/Rdatasets. The `.csv` files that the scripts write are results computed
from them.

**Running.** `pip install numpy scipy pandas scikit-learn xgboost-cpu pyod contourpy` for Python 3.15.
Run the Python scripts from `python/`. `data.py` downloads its files (about 105 MB) from GitHub on
first use. A machine with 8 GB of memory is enough if the scripts run one after the other. The slow
ones on two cores are `labels.py`, `tables.py`, `attacks.py`, `sample_size.py` (two to four minutes
each), `exercises_check.py` and `scaling.py` (one to two minutes each).

Run the crates with `cargo run --release` from their own folders, after `for_rust.py` has written its
files, and `cargo test --release` in `anomaly-rs` (`cargo_test.out` was saved with
`-- --test-threads=1`, which keeps the order of the tests). `.cargo/config.toml` lets the compiler use
the vector instructions of the machine on which it runs. Without it, `few.rs` is 28 times slower,
because `mul_add` then becomes a function call; `runs/plain/` holds these runs.

**Timings.** `STEPS=timings ./run_all.sh` runs `timings.py`, `anomaly-rs` with and without the vector
instructions, and `anomaly-ext` in turn, four rounds, about seven minutes. The chapter gives ranges
over the four runs (`cd runs && python ranges.py`). The machine is a shared cloud VM with two cores, an
Intel Xeon at 2.30 GHz with AVX-512, and 8 GB of memory. A number can differ noticeably between runs,
so compare within a run. Set `PYTHON` to choose the interpreter. The forests of
`extended-isolation-forest` start from random seeds, so their AUC changes a little from run to run.
