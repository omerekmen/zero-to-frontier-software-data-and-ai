# Part II — Programming and tools: the code

Every program, script and saved output behind Part II of the guide (chapters 2.1 to 2.11).
Each chapter's text quotes these files; the numbers in the text come from the saved outputs here.

## Layout

| Directory | What it holds |
| --- | --- |
| `python/` | One script per layer, `ch2_N_<topic>.py`, with its saved output next to it (`.out`), plus each chapter's exercise checks (`ch2_N_exercise_check.py` or `ch2_N_exercises.py`) |
| `python/tinyfit/` | Chapter 2.2's example package (src layout, tests, a command) |
| `python/figures/` | The images of chapter 2.5 |
| `rust/ch2_7/` | Chapter 2.7: Rust from zero; `errors/` holds programs that must fail to compile |
| `rust/ch2_8/` | Chapter 2.8: numerical Rust, with its criterion benchmark and assembly listings |
| `rust/strided/` | Chapter 2.8's strided-access experiment |
| `rust/ch2_9/` | Chapter 2.9: linfa, Polars, Candle, Burn, tokenizers, tract |
| `rust/ch2_10/` | Chapter 2.10: the `ridekit` Python extension module (PyO3, maturin) |
| `rust/ch2_10_exercises/` | Chapter 2.10's exercise checks, a second extension module |
| `ridefare/` | Chapter 2.11: a complete small ML project with its own `pyproject.toml` and `uv.lock` |
| `shell/` | Shell scripts that drive the chapters (environments, packaging, sessions) |

Not included, because they are generated or large: `python/data/`, `python/models/`, every `target/`
and `target-native/` directory, virtual environments, and `ridefare/runs/`.

## Versions used

- Python 3.15.2 (and the free-threaded 3.15.2t build for chapter 2.2), with the packages each chapter
  names (NumPy 2.5.5, pandas 3.1.2, Polars 2.2.0, Matplotlib 3.11.2, PyTorch 2.15.0 (CPU build),
  scikit-learn 1.10.0, SciPy 1.18.1, tokenizers 0.23.3, PyArrow 26.0.1, pytest 9.2.0, Hypothesis 6.173.2,
  mypy 2.4.1, ruff 0.17.7); uv 0.13.13 for environments. Rechecked on December 12, 2026.
- Rust 1.100.1 (edition 2024). Crate versions are pinned in each crate's `Cargo.lock`; every crate is on
  its newest stable release (Burn 0.23 and tokenizers 1.0 were still pre-releases).
- maturin 1.16.0 for chapter 2.10.

The first edition of these chapters was run with Python 3.13 and Rust 1.97. A few logs from those runs
are kept because the text cites them: `rust/ch2_8/bench_logs/unaligned_*.out` (criterion runs with
unaligned inputs) and `rust/ch2_8/bench_logs/rust1.97/` (the aligned runs), `rust/ch2_9/rust1.97/` (build times, and the earlier native Polars runs) and
`rust/ch2_10/rust1.97/` (the first maturin build).

## Running it

Run the Python scripts from `python/`; most read the generated data, so create it first:

```bash
cd python
python ch2_4_make_data.py        # data/rides.csv, data/rides.parquet, data/cities.csv
python ch2_6_train.py            # models/fare_mlp.pt, used by chapter 2.9
python ch2_9_export.py           # data/fare_features.csv, models/fare_mlp.safetensors and .onnx
python ch2_9_tokenizers.py       # models/tokenizer_python.json, data/corpus_files.txt
python ch2_11_corrupt.py         # data/rides_corrupt.csv, for chapter 2.11
```

Rust programs run from their crate's directory, for example:

```bash
cd rust/ch2_9
cargo run --release --bin deploy
RAYON_NUM_THREADS=1 cargo run --release --bin exercises
cargo test --release
```

Chapter 2.10's module is built into a wheel and installed, then used from `python/`:

```bash
cd rust/ch2_10
maturin build --release -o dist
pip install --force-reinstall dist/ridekit-0.1.0-cp311-abi3-manylinux_2_34_x86_64.whl
python -m pytest tests
cd ../ch2_10_exercises
CARGO_TARGET_DIR=../ch2_10/target maturin build --release -o dist && pip install dist/*.whl
```

Chapter 2.11's project has its own locked environment:

```bash
cd ridefare
uv sync
./check.sh                       # format, lint, strict types, tests with coverage
../shell/ch2_11_session.sh       # validate, train, predict on the real data
```

## Files that fail checks on purpose

These demonstrate errors and are excluded from the lint and type checks:
`python/ch2_1_basics.py` and `python/ch2_1_exercise_check.py` (they trigger and catch errors),
`python/ch2_1_traceback.py` (an undefined name, to show a traceback),
`python/ch2_2_typing_bugs.py` and `python/ch2_10_typing_bugs.py` (mistakes for mypy to find),
`rust/ch2_7/errors/` (programs the compiler must reject), and `ridefare/demo/` (a test that must fail).

## Checks run before release

- `ruff format --check` and `ruff check` on `python/`: clean apart from the files above.
- `mypy` on every other script in `python/`: clean.
- `cargo fmt --check`, `cargo clippy --release --all-targets -- -D warnings` and `cargo test --release`
  in every crate: no warnings, all tests pass (ch2_7: 7, ch2_8: 4, ch2_9: 2, ch2_10: 2, strided: 5).
- `pytest` for `ridekit` (9 tests) and `tinyfit` (3 tests); `ridefare/check.sh` (24 tests, 98% coverage).

Timings in the saved outputs are from a two-core virtual machine with an AVX-512 Intel Xeon; expect
different absolute numbers on other machines, and similar ratios. Timed programs were run four times in
turn, and each saved `.out` is the fourth run; `shell/ch2_9_tokenize_pairs.sh` times the Python and
Rust tokenizers in alternation, and `shell/ch2_2_install_timing.sh` times pip against uv.
