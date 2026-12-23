# Part 0 — Orientation: code

The programs behind chapters 0.5, 0.6, 0.9 and 0.10, with their saved outputs (`.out`).

| Path | Chapter |
| --- | --- |
| `python/recipe.py` | 0.5 The ML recipe: data, model, loss, optimizer and evaluation as separate parts |
| `recipe-rs/` | 0.5: the same recipe in Rust, with traits for model, loss and optimizer |
| `python/bias_variance.py` | 0.6 Learning as function approximation: bias and variance by simulation |
| `python/check_setup.py` | 0.9 Your workstation: checks Python, NumPy, scikit-learn and PyTorch |
| `workstation/compose.yaml` | 0.9: PostgreSQL and Redis in Docker; `databases.sh` holds the commands of step 6 |
| `workstation/hello.ts` | 0.9: a first TypeScript file for Node.js |
| `workstation/check_tools.py` | 0.9: which tools of the series does this computer have? |
| `packages/look.py` | 0.9: look at a package on PyPI, crates.io or npm before you add it |
| `packages/python-3.15.txt` | The exact versions of the Python packages of all chapters; two more files hold those of the few programs that need Python 3.14 |
| `tour/tour.py` | 0.10 From app to model: one ride through the whole stack; start here |
| `tour/service.py` | 0.10: the service with its database, and the door to the network |
| `tour/pipeline.py` | 0.10: events, receipts, lake, tables, tests, dashboard and model |
| `tour/waiting.py` | 0.10: the clock of the service and the clock of the phone |
| `tour/late.py` | 0.10: the numbers behind the chart (writes `late.csv`); run it after `tour.py` |
| `tour/test_tour.py` | 0.10: three promises that the stack keeps |
| `tour/runs/` | Four runs of `tour.py` and `waiting.py`, and one run of the tour whose answers leave in two pieces (88 seconds) |

**Running.** Run the Python files with `uv run python <file>` in a project with the packages
`numpy scikit-learn duckdb pytest` (and PyTorch for `check_setup.py`, if you like). Start the files
of `tour/` from inside that folder: `tour.py` writes everything into `tour/data` and empties this
folder first. The tests run with `uv run pytest`. `packages/look.py` needs no packages, only the
internet. Run the Rust crate with `cargo run --release` and
its tests with `cargo test --release` inside `recipe-rs/`.

**Tested** on Linux with two cores (Intel Xeon, 2.30 GHz) on December 23, 2026: Python 3.15.2,
NumPy 2.5.5, scikit-learn 1.10.0, DuckDB 2.0.1, PyTorch 2.15.0 (CPU build), Node.js 26.15.1,
Docker 29.9.3 with Compose 5.7.1. The Rust crate was tested with Rust 1.100.1 (edition 2024):
`cargo fmt --check`, `cargo clippy -- -D warnings` and `cargo test --release` (3 tests) pass. The
compose file was tested with the official images from Docker Hub (PostgreSQL 19.0 and Redis 8.12.2).
