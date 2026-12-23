# Chapter 12.16 — Causal inference: code

| Path | What it holds |
| --- | --- |
| `python/data.py` | The data, downloaded on first use and checked by their SHA-256 (`digests.txt`): a job programme and a survey, smokers, elections, cholera, an e-mail experiment, the orders of a record shop |
| `python/trial.py` | Two groups by lot: effect, size of a test, lottery check, CUPED, ratios, an interval for any time |
| `python/graph.py` | Causal graphs: blocked paths, and the smallest fair sets of columns |
| `python/adjust.py` | Effects without a lottery: standardized, weighted, doubly robust, on the treated |
| `python/natural.py` | A sharp border, and a push from outside |
| `python/uplift.py` | Two models, the X-learner, the uplift curve and its area |
| `python/first_picture.py` | The job programme, compared with the survey and with the losing lot (writes `first_picture.csv`) |
| `python/worked_example.py` | The six problems of the worked example |
| `python/checks.py` | The methods against tea-tasting, SciPy, networkx, DoubleML, rdrobust and linearmodels |
| `python/which_columns.py` | The coupon world: which columns belong into the model? |
| `python/smoking.py` | Weight after the last cigarette, and how strong a hidden cause would have to be |
| `python/email_test.py` | An experiment from the plan to the result |
| `python/less_noise.py` | CUPED on real customers, and a limit for very large ones (writes `less_noise.csv`) |
| `python/wrong_unit.py` | Orders as rows, although customers were drawn |
| `python/peeking.py` | Looking 23 times, and an interval that allows it (writes `peeking.csv`) |
| `python/winners.py` | What a significant result is worth |
| `python/subgroups.py` | The best group of many, and the same group again |
| `python/programme.py` | Six methods instead of the lottery, and their placebo test (writes `programme.csv`) |
| `python/natural_experiments.py` | Cholera, close elections, and what a visit is worth (writes `elections.csv`) |
| `python/who_gets_it.py` | Uplift models for two e-mails (writes `uplift.csv`) |
| `python/policy.py` | Which rule for the e-mails brings the most visits? |
| `python/marketplace.py` | A coupon test in a simulated city whose riders share the cars |
| `python/same_numbers.py` | Three worlds with the same table |
| `python/two_chances.py` | Doubly robust with wrong models, and models that have seen the rows |
| `python/exercises_check.py` | The numbers in the exercise answer sketches |
| `python/for_rust.py` | Data and answers for the Rust programs (writes `data/rust/`) |
| `python/timings.py` | What the parts cost |
| `causal-rs/` | Dependency-free Rust: a lottery without a memory, six sums per group, causal graphs, a causal forest; 14 tests, and timings |
| `run_all.sh` | Every script once, then the four timing rounds (see below) |
| `runs/` | All four runs of each timed program, `ranges.py` and its output `ranges.txt`, `log.txt` and `machine.txt` |

Every script's saved output is next to it (`.out`); the crate's outputs are `causal-rs/causal-rs.out`
and `causal-rs/cargo_test.out`. For timed programs this is the fourth of the four runs in `runs/`.

**Data.** The files are not in this repository. The job programme (LaLonde, 1986, in the version of
Dehejia and Wahba, 1999), the survey, the smokers (NHEFS), the elections (Lee, Moretti and Butler, 2004)
and the table of John Snow come from the R package causaldata, through
github.com/vincentarelbundock/Rdatasets. The e-mail experiment is Kevin Hillstrom's MineThatData
challenge of 2008, from a copy in github.com/nharrison917/Hillstrom_analysis. The orders of the record
shop CDNOW (Fader and Hardie) come from github.com/CamDavidsonPilon/lifetimes. The coupon world, the
taxi app, the pill and the world of `two_chances.py` are simulated. The `.csv` files that the scripts
write are results computed from the data.

**Running.** `pip install numpy scipy pandas scikit-learn tea-tasting doubleml networkx rdrobust
linearmodels` for Python 3.15. Run the Python scripts from `python/`. `data.py` downloads its files
(about 8 MB) from GitHub on first use. All scripts together take about four minutes on two cores. The
slowest is `two_chances.py` with more than two minutes.

Run the crate with `cargo run --release` from its own folder, after `for_rust.py` has written its
files, and test it with `cargo test --release` (`cargo_test.out` was saved with `-- --test-threads=1`,
which keeps the order of the tests). `.cargo/config.toml` lets the compiler use the vector instructions
of the machine on which it runs.

**Timings.** `STEPS=timings ./run_all.sh` runs `timings.py` and `causal-rs` in turn, four rounds, about
four minutes. The chapter gives ranges over the four runs (`cd runs && python ranges.py`).
The machine is a shared cloud VM with two cores, an Intel Xeon at 2.30 GHz with AVX-512, and 8 GB of
memory. A number can differ noticeably between runs, so compare within a run. Set `PYTHON` to choose
the interpreter.
