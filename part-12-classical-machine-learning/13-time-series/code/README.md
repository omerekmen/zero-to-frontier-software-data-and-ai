# Chapter 12.13 — Time series: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The data, downloaded on first use and checked by their SHA-256: the Nile, airline passengers, car drivers killed or badly hurt, the 3,003 series of the M3 competition, 414 hourly series of the M4 competition, half-hourly electricity demand of Victoria, 2,674 spare parts, overnight trips in Australia |
| `python/worked_example.py` | The six problems of the worked example |
| `python/first_picture.py` | Airline passengers with the last two years hidden (writes `first_picture.csv`) |
| `python/series.py` | Autocorrelation, partial autocorrelation (Durbin and Levinson), the Ljung-Box test; against statsmodels |
| `python/kalman.py` | The Kalman filter, the smoother, fitting; the Nile, with and without gaps (writes `nile.csv`) |
| `python/arima.py` | Seasonal ARIMA with the exact likelihood; against statsmodels |
| `python/ets.py` | Exponential smoothing with the best start, and the choice of its parts; against statsmodels |
| `python/scores.py` | MASE, sMAPE, pinball loss, and test windows that move forward in time, with a small example |
| `python/m3_forecasts.py` | Forecasts of statsforecast for all M3 series, for the future and for the end of the past (Python 3.14; writes `m3_forecasts.npz`, which is included) |
| `python/which_model.py` | Exponential smoothing, Theta, ARIMA, their average, and choosing per series (writes `which_model.csv`) |
| `python/intervals.py` | Do 95% ranges hold 95%? And a repair from past errors (writes `intervals.csv`) |
| `python/demand.py` | Tomorrow's electricity: what may be known at midnight, the record peak, a shuffled test (writes `demand.csv`) |
| `python/lags.py` | One boosting model for 414 hourly series |
| `python/seatbelts.py` | The effect of a law, with a structural model (writes `seatbelts.csv`) |
| `python/spare_parts.py` | Demand that is mostly zero, by error and by cost |
| `python/blind_spot.py` | A rule without chance that looks like noise, and long autoregressions |
| `python/spurious.py` | Regressions between independent random walks |
| `python/unit_root.py` | The Dickey-Fuller test: its distribution, its power, and what a wrong answer costs |
| `python/horizon.py` | How errors grow with the horizon, and what estimating costs |
| `python/combine.py` | Averages, learned weights, and picking the best |
| `python/adaptive.py` | Ranges that correct themselves (Gibbs and Candes; writes `adaptive.csv`) |
| `python/hierarchy.py` | Forecasts that add up over regions, states and purposes (Python 3.14; writes `hierarchy.csv`) |
| `python/timings.py` | The methods of this chapter against statsmodels, and boosting as the table grows |
| `python/timings_statsforecast.py` | The automatic methods of statsforecast on 200 monthly series (Python 3.14) |
| `python/export_for_rust.py` | Writes the data that the crates read, into `for_rust/` |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/for_rust/` | The files that `export_for_rust.py` writes for the crates; not in this repository, because they hold copies of other people's data |
| `timeseries-rs/` | Dependency-free Rust: exponential smoothing, Theta, seasonal ARIMA, Kalman filter and smoother, on several threads; 11 tests, and timings |
| `timeseries-ext/` | Rust with anofox-forecast 0.23.0 and augurs 0.11.1 next to timeseries-rs, on 200 monthly series |
| `run_all.sh` | The four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crates' outputs are `timeseries-rs.out`,
`cargo_test.out` and `timeseries-ext.out`. The outputs of the timed programs are copies of the
fourth run.

**Running.** `pip install numpy scipy pandas scikit-learn xgboost-cpu statsmodels rdata` for Python
3.15; for Python 3.14 `pip install statsforecast rdata joblib` (statsforecast 2.1.1 has no build
for 3.15 and needs pandas below 3). Run the Python scripts from `python/`. `data.py` downloads its
files (4 MB) from GitHub on first use. `m3_forecasts.py`, `hierarchy.py` and
`timings_statsforecast.py` need Python 3.14, everything else runs with 3.15. `m3_forecasts.py` takes
about 45 minutes on two cores; its result is included, so `which_model.py`, `intervals.py` and
`exercises_check.py` run without it. The other slow ones are `lags.py`, `hierarchy.py` and
`exercises_check.py` (two to three minutes each). Do not start several of the boosting scripts at
once: they use all cores, and fighting for them makes each one many times slower.

Run `export_for_rust.py` once, then the crates with `cargo run --release` from their own folders, and `cargo test --release` in
`timeseries-rs` (`cargo_test.out` was saved with `-- --test-threads=1`, which keeps the order of the
tests). The first build of `timeseries-ext` takes about three minutes.

**Timings.** `run_all.sh` (after `export_for_rust.py` and `cargo build --release` in both crates)
runs `timings.py`, `timings_statsforecast.py`, `timeseries-rs` and `timeseries-ext` in turn, four
rounds, about 28 minutes. The chapter gives ranges over the four runs (`cd runs && python
ranges.py`). The machine is a shared cloud VM with two cores, an Intel Xeon at 2.10 GHz and 8 GB of
memory. A number can differ noticeably between runs, so compare within a run. Set `PYTHON` and
`PYTHON314` to choose the interpreters.

Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, scikit-learn 1.10.0, xgboost
3.5.0, statsmodels 0.15.0 and rdata 1.1.0; with Python 3.14.6, statsforecast 2.1.1 and pandas
2.3.3; and with Rust 1.100.1 (edition 2024), on December 23, 2026. `ruff format --check` and `ruff
check` (ruff 0.17.8, run from `python/`) and `mypy --ignore-missing-imports` (mypy 2.5.0) pass;
`cargo fmt --check` and `cargo clippy --all-targets -- -D warnings` pass for both crates, and `cargo
test` passes for timeseries-rs (11 tests).

Findings that the chapter explains:

1. The scripts give the numbers of statsmodels: the airline model with its weights, variance and
   log-likelihood, the variances of the Nile (15,099 and 1,469), and the effect of the seat belt law.
2. On the 3,003 series of the M3 competition, the average of exponential smoothing, Theta and ARIMA
   has a MASE of 1.328, better than each of them (1.382, 1.362, 1.443) and than choosing the best one
   per series on the end of its past (1.406). The winner on the past wins again in 34%.
3. For tomorrow's electricity demand, a test with shuffled rows promises an error of 77 MW; learning
   only from the past gives 219.
4. At the record demand of 2014, boosting is 1,712 MW too low although it knows the temperature; a
   linear model with bends is 812 too low.
5. One boosting model for 414 hourly series reaches a MASE of 0.794; the best entry of the M4
   competition had 0.801.
6. The law on seat belts went with 21.1% fewer drivers killed or badly hurt (95% range 13.6% to
   28.0%).
7. For spare parts, "always 0" has the smallest mean absolute error and the highest cost.
8. The 95% ranges of the automatic methods hold 73% to 94% of the true values. Stretched by the
   errors of the past, they hold 93% to 98%.
9. Of pairs of independent random walks with 100 values, 76% look significantly related.
10. A range that corrects itself every day holds 89.4% of the demand of 2014 instead of the promised
    90%; a fixed one 84.7%, and 50% in January.
11. Forecasts that add up are 6.0% better for the regions of Australia and 18.2% worse for the whole.
12. Following 286 series month by month, new values lower the MASE from 0.854 to 0.521; choosing new
    weights every month as well lowers it to 0.494, for twenty times the work.
13. For 200 monthly series, exponential smoothing with 12 models takes 20 ms per series in
    timeseries-rs, 63 to 65 ms in anofox-forecast and 74 to 79 ms in statsforecast, with a similar
    error.
