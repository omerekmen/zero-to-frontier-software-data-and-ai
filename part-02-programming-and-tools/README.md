# Part II: Programming and tools

[Contents](../README.md) · [Roadmap](../ROADMAP.md)

Part II teaches the two languages the series uses: Python for experimenting and Rust for fast, safe production code. It starts from what a program is, for readers who have never written one, and ends with the engineering practices that keep machine learning code correct and reproducible.

Python and Rust split the work along one line. Python is where ideas get tried, plotted and trained; Rust is where code that must be fast, memory-safe or long-running gets rewritten. Chapter [2.10](10-python-and-rust-together.md) joins them, so one project can use each where it is strongest.

## Who should read what

| Reader | Start with | Then |
| --- | --- | --- |
| Never written a program (L1) | 2.1, then the L1 layers of 2.2 and 2.5 | 2.3; Part I 1.1 if you skipped it |
| Junior engineer (L2) | The L2 layers of 2.2 to 2.7, plus the testing layer of 2.11 | Part XII, which uses 2.3, 2.4 and 2.6 directly |
| Mid-level engineer (L3) | 2.3 memory layout, 2.6, 2.8 and 2.11 | Part XIII (deep learning) |
| Python developer new to Rust | 2.7, then 2.8 and 2.10 | 2.9 |
| Rust developer new to ML | 2.3 and 2.6 for the Python side, then 2.9 and 2.10 | Part XII |
| Senior or architect (L4–L5) | The At scale and Architecture layers of 2.6, 2.8, 2.10 and 2.11 | Parts XV and XVII |
| Researcher (L6) | 2.3, 2.6 and 2.8 at L4–L5; Part II has no L6 layers | Part XIX |

## Chapters

Each chapter uses the layered L1–L6 template from [the roadmap](../ROADMAP.md). A chapter skips layers that do not apply; 2.1, for example, stops at L1.

| Ch | Chapter | Covers | Levels | Status |
| --- | --- | --- | --- | --- |
| 2.1 | [Programming from zero](01-programming-from-zero.md) | What a program is, values and variables, control flow, functions, reading errors | L1 | In review |
| 2.2 | [Python for ML](02-python-for-ml.md) | Data structures, classes, typing, environments, notebooks, packaging | L1–L3 | In review |
| 2.3 | [NumPy and vectorization](03-numpy-and-vectorization.md) | Arrays, broadcasting, memory layout, why Python loops are slow | L2–L4 | In review |
| 2.4 | [Tabular data tools](04-tabular-data-tools.md) | pandas and Polars: loading, reshaping, joining, aggregating | L2–L3 | In review |
| 2.5 | [Visualization](05-visualization.md) | Matplotlib and the principles of a clear chart | L1–L3 | In review |
| 2.6 | [PyTorch](06-pytorch.md) | Tensors, devices, autograd, modules, data loaders, compilation | L2–L4 | In review |
| 2.7 | [Rust from zero](07-rust-from-zero.md) | Ownership, borrowing, lifetimes, traits, generics, error handling, cargo | L2–L4 | In review |
| 2.8 | [Numerical Rust](08-numerical-rust.md) | ndarray and nalgebra, iterators, rayon parallelism, SIMD, benchmarking with criterion | L3–L5 | In review |
| 2.9 | [The Rust ML ecosystem](09-the-rust-ml-ecosystem.md) | linfa, Burn, Candle, Polars, tokenizers | L3–L5 | In review |
| 2.10 | [Python and Rust together](10-python-and-rust-together.md) | PyO3 and maturin, zero-copy data sharing with Apache Arrow | L3–L5 | In review |
| 2.11 | [Software engineering for ML](11-software-engineering-for-ml.md) | Git, testing ML code, reproducibility, project structure, code review | L2–L5 | In review |

## Reading order

![Two tracks, Python and Rust, meet in 2.10. Part II reading order · a Python track and a Rust track](images/overview-1-two-tracks-python-and-rust-meet.png)

*Part II reading order · a Python track and a Rust track*

Arrows give the suggested reading order; the last line of each box names its hard prerequisites. The tracks can be read one after the other or side by side. A Python developer can start at 2.7, and a Rust developer can read 2.2 and 2.3 for the Python side and then go straight to 2.10.

## Conventions

Part II keeps Part I's rules for code and numbers and adds a few for style, so a listing can be trusted and copied as printed.

- **Listings are complete.** Each one is a whole file that runs on its own, printed exactly as saved. Rust crates show `Cargo.toml`, the library code and a summary of the tests.
- **Outputs are real.** Every printed result is copied from a saved run. Timings are given as ranges over several runs, because they vary from machine to machine.
- **Results reproduce.** Random code sets a fixed seed, so counts, errors and test results match on any machine.
- **Style is checked.** Python passes `ruff check` and `ruff format --check`; from 2.2 on, functions carry type hints and pass `mypy`. Rust passes `cargo fmt --check` and `cargo clippy` with no warnings.
- **A CPU is enough.** Nothing in Part II needs a GPU. Where a GPU changes the code, as with devices in 2.6, the chapter shows what changes.
- **Names follow the chapter.** Python scripts are named `ch2_x_topic.py`; each Rust crate sits in its own folder under `rust/`.

Chapter [2.2](02-python-for-ml.md) shows how to set up a Python environment with `venv` or `uv`, and 2.7 how to install Rust with `rustup`. The exact versions every listing was tested with are under Code for this part.

## Code for this part

Every program, script and saved output behind these chapters is in the folder [`code`](code/), with a `README.md` that explains the layout and how to run everything. Its main directories: `python/` holds one script per layer, `ch2_N_<topic>.py`, with its saved output beside it, plus each chapter's exercise checks and chapter [2.2](02-python-for-ml.md)'s `tinyfit` package; `rust/` holds the cargo packages of chapters [2.7](07-rust-from-zero.md) to [2.10](10-python-and-rust-together.md), including the `ridekit` extension module; `ridefare/` is chapter [2.11](11-software-engineering-for-ml.md)'s project, with its lockfile; and `shell/` holds the scripts that drive environments and sessions. Generated files are left out and recreated by the scripts: the ride data, the trained models and the build directories.

The versions used: Python 3.15.2 with the packages each chapter names (NumPy 2.5, Polars 2.2.0, PyTorch 2.15, scikit-learn 1.10.0 and others), uv 0.13.13, Rust 1.100.1 with the 2024 edition, and maturin 1.16.0, all rechecked on December 11, 2026. Crate versions are pinned in each `Cargo.lock`, and chapter [2.11](11-software-engineering-for-ml.md)'s Python packages in its `uv.lock`.

To reproduce the chapters, start in `python/`: `ch2_4_make_data.py` generates the million rides that most chapters use, `ch2_6_train.py` trains the fare network that chapter [2.9](09-the-rust-ml-ecosystem.md) reuses, and `ch2_9_export.py` and `ch2_9_tokenizers.py` write the files chapter [2.9](09-the-rust-ml-ecosystem.md)'s Rust programs read. Each Rust package then runs from its own directory with `cargo run --release --bin <name>`; chapter [2.10](10-python-and-rust-together.md)'s module is built with `maturin build --release` and installed with pip; chapter [2.11](11-software-engineering-for-ml.md)'s project runs every check with `./check.sh`.

The checks run before release: `ruff` and `mypy` on every Python script except five that contain mistakes on purpose (they are listed in the README); `cargo fmt`, `cargo clippy` and `cargo test` in every Rust package, with no warnings and all tests passing; and the test suites of `tinyfit`, `ridekit` and `ridefare`, which pass. Timings come from a two-core virtual machine and will differ on other hardware; the ratios between approaches are what carries over.

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
