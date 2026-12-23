# Chapter 12.12 — Probabilistic models: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The data, downloaded on first use and checked by their SHA-256: eruptions of a geyser, daily returns of a stock index, a crash test, 18 baseball players, radon in 919 houses, the strength of concrete, prices of diamonds, 14 networks of the bnlearn repository, and reference draws for the eight schools |
| `python/worked_example.py` | The five problems of the worked example |
| `python/first_picture.py` | Curves before and after five measurements (writes `first_picture.csv` and `first_points.csv`) |
| `python/bayesnet.py` | Bayesian networks: exact answers by variable elimination |
| `python/pgmpy_check.py` | The same answers from pgmpy (Python 3.14) |
| `python/hmm.py` | Hidden Markov models: filtering, smoothing, the best path, fitting; against hmmlearn |
| `python/gp.py` | Gaussian processes: predictions, the evidence and its slope; against scikit-learn |
| `python/mcmc.py` | Metropolis, and NUTS with its warm-up; against the reference posterior of the eight schools |
| `python/diagnostics.py` | R-hat and the effective sample size; against ArviZ |
| `python/vi.py` | The best normal approximation, with random numbers that stay fixed, and its repair by weighting |
| `python/small_groups.py` | 18 batters and 85 counties: each on its own, all together, and the way in between (writes `baseball.csv`) |
| `python/hidden_states.py` | Calm and nervous markets, and a test that sees the future (writes `regimes.csv`) |
| `python/small_tables.py` | The strength of concrete from 50 to 800 samples, with uncertain settings |
| `python/tuning.py` | Bayesian optimization of a boosting model over 1,200 candidates (writes `tuning_pool.csv` and `tuning.csv`) |
| `python/did_it_work.py` | A funnel and two hills: when a sampler fails, and what the checks say (writes `funnel.csv`) |
| `python/elimination_cost.py` | The largest table of exact inference in 13 networks and in grids |
| `python/forgetting.py` | What a hidden chain forgets, and how often a fit finds the best model |
| `python/error_bars.py` | What the error bars of a Gaussian process promise, and what they hold with the wrong kernel |
| `python/dimensions.py` | The cost of an independent draw from 1 to 1,000 unknowns (writes `dimensions.csv`) |
| `python/too_narrow.py` | What independent factors get wrong, two hills, and the highest point of the radon model (writes `too_narrow.csv`) |
| `python/normal_limit.py` | How fast a posterior becomes normal, and what happens when the model is wrong |
| `python/radon_model.py` | The posterior of the radon model with its gradient, used by several scripts |
| `python/flights_data.py`, `python/many_rows.py`, `python/updating.py` | A logistic regression on 327,346 flights: sampling against a normal approximation, and monthly updates |
| `python/gp_scale.py` | Gaussian processes for 43,920 diamonds: exact, with inducing points, with neighbours |
| `python/samplers.py`, `python/nutpie_run.py` | Six NUTS programs on the radon model (nutpie needs Python 3.14) |
| `python/timings.py` | Networks, hidden chains and Gaussian processes as they grow |
| `python/export_for_rust.py` | Writes the data and the reference answers that the crates read, into `for_rust/` |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/*.csv` | Chart data, and the errors of the 1,200 candidates of `tuning.py` |
| `python/for_rust/` | The files that `export_for_rust.py` writes for the crates; not in this repository, because they hold copies of other people's data |
| `probmodels-rs/` | Dependency-free Rust: networks, hidden Markov models, Gaussian processes on several threads, NUTS and its checks; 10 tests, and timings |
| `probmodels-ext/` | Rust with nuts-rs 0.19.1 (NUTS and WALNUTS), egobox-gp 0.40.0, friedrich 0.6.0 and bio 4.2.2 on the same data |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `gp_points.py` (writes the chart data `python/gp_scale.csv`), `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crates' outputs are `probmodels-rs.out`,
`cargo_test.out` and `probmodels-ext.out`. The outputs of the timed programs are copies of the
fourth run.

**Running.** `pip install numpy scipy pandas scikit-learn xgboost-cpu hmmlearn arviz pymc numpyro
blackjax nycflights13==0.0.3` for Python 3.15; for Python 3.14 `pip install pgmpy pymc nutpie
numpy scipy`. Run the Python scripts from `python/`. `data.py` downloads its files (4.4 MB) from
GitHub on first use. Run `export_for_rust.py` once, then the crates with `cargo run --release` from their own folders, and
`cargo test --release` in `probmodels-rs`. After a new `export_for_rust.py`, some answers in
`for_rust/` can differ in the last digit, because tables are multiplied in another order.
`tuning.py` reads `tuning_pool.csv`; without that file it tries all 1,200 candidates again, which
takes much longer. The slow ones are `forgetting.py` and `exercises_check.py` (4 minutes each),
`error_bars.py` and `small_groups.py` (2 minutes each).

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both crates)
runs `timings.py`, `samplers.py`, `gp_scale.py`, `many_rows.py`, `nutpie_run.py`, `probmodels-rs`
and `probmodels-ext` in turn, four rounds, about 24 minutes. Each number is one call; the chapter
gives ranges over the four runs (`cd runs && python ranges.py`). The machine is a shared cloud VM
with two cores, an Intel Xeon at 2.10 GHz and 8 GB of memory; the libraries use both cores where
they can. A number can differ noticeably between runs, so compare within a run. The third run of
`probmodels-rs` was repeated, because another program had disturbed it (`log.txt`). Set `PYTHON`
and `PYTHON314` to choose the interpreters.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, scikit-learn 1.10.0, xgboost
3.5.0, hmmlearn 0.3.3 (built from source), PyMC 6.5.1, ArviZ 1.4.0, NumPyro 0.23.0, JAX 0.12.2 and
BlackJAX 1.7.1; with Python 3.14.6, pgmpy 1.1.2 and nutpie 0.16.11; and with Rust 1.100.1 (edition
2024), on December 22, 2026. `ruff format --check` and `ruff check` (ruff 0.17.8, run from
`python/`) and `mypy --ignore-missing-imports` (mypy 2.5.0) pass; `cargo fmt --check` and
`cargo clippy --all-targets -- -D warnings` pass for both crates, and `cargo test` passes for
probmodels-rs (10 tests). PyMC 6.5.1 cannot use BlackJAX 1.6 or newer as its sampler (PyMC issue
8367), so `samplers.py` runs BlackJAX on the density itself.

Findings that the chapter explains:

1. The scripts give the numbers of the libraries: networks like pgmpy to 2e-16, the hidden Markov
   model of the geyser like hmmlearn to 3e-06, the evidence of a Gaussian process like
   scikit-learn's to three decimals, and the posterior of the eight schools within 0.016 standard
   deviations of the published reference.
2. Partial pooling cuts the error of forecasts for 18 batters from 0.069 to 0.038.
3. A rule for holding a stock index has a ratio of return to spread of 1.99 with smoothed states
   and of 0.08 with what was known the evening before. Always holding has 0.78.
4. With 50 samples, 95% intervals of a Gaussian process with the best settings hold 84% of the new
   values; averaged over uncertain settings they hold 94%.
5. Written in the obvious way, the model of the eight schools never reaches small spreads between
   the schools (0.0% of the draws instead of 5%) and reports 270 broken paths.
6. If all chains start in the same hill, R-hat is 1.00 and 30% of the posterior is missing.
7. An independent draw from 1,000 normal unknowns costs a random walk 3,129 evaluations and
   Hamiltonian Monte Carlo 11.
8. Independent normal factors give the spread between the counties in the radon model half of its
   true standard deviation, 0.024 instead of 0.049.
9. On the radon model with its 90 unknowns, the worst unknown gets 124 to 154 effective draws per
   second from `mcmc.py`, 199 to 218 from PyMC, 2,236 to 2,504 from nutpie, 3,602 to 4,086 from
   `probmodels-rs` and 4,205 to 4,768 from nuts-rs.
10. With 10,000 flights and 27 weights, a normal approximation takes 0.013 s and sampling 30 s, and
    both forecast equally well (log loss 0.5291).
11. WALNUTS (nuts-rs 0.19.1) samples even the badly written model of the eight schools: 5.3% of the
    draws in the neck instead of 5.0%, where NUTS gets lost. The well written model gives 50 times
    as many effective draws.
12. friedrich 0.6.0 states a wrong slope for the length scale of its Matern 5/2 kernel (1.67
    instead of 0 at distance 0), so its fit runs away. Its squared exponential, exponential and
    Matern 3/2 kernels are right.
