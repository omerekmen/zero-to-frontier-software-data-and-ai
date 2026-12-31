# Data in this repository

Most programs create their data themselves, or download them from their source on the first run and compare them with a saved SHA-256. This page lists the data of other people of which a copy or an excerpt is in this repository, so that the programs run at once. These data keep their own licences.

| Data | Chapters | Source | Licence |
| --- | --- | --- | --- |
| Handwritten digits, 1,797 pictures of 8 × 8 pixels | 1.3, 12.3, 12.6, 12.8 to 12.11 | Alpaydin and Kaynak, *Optical Recognition of Handwritten Digits*, UCI Machine Learning Repository, through scikit-learn | CC BY 4.0 |
| Breast cancer, 569 tumours | 12.3, 12.6 to 12.9 | Wolberg, Mangasarian, Street and Street, *Breast Cancer Wisconsin (Diagnostic)*, UCI Machine Learning Repository, through scikit-learn | CC BY 4.0 |
| Diabetes, 442 patients | 12.2 | Efron, Hastie, Johnstone and Tibshirani, “Least angle regression”, 2004, through scikit-learn | The source names none |
| Doctor visits, RAND Health Insurance Experiment | 12.3, 12.4 | RAND Corporation, through statsmodels | Public domain |
| What 5,174 people mean by words such as *probably*, counted, in `words/` | 5.11 | Adam Kucharski, *CAPphrase*, 2026, [10.5281/zenodo.18750055](https://doi.org/10.5281/zenodo.18750055) | CC BY 4.0 |
| Numbers and titles of 749 PEPs and 647 RFCs, in `log/` | 5.11 | [python/peps](https://github.com/python/peps) and [rust-lang/rfcs](https://github.com/rust-lang/rfcs) | Public domain or CC0, and MIT or Apache 2.0 |
| Numbers from the histories of six programs, in `history/`: no code, and no names of people | 5.12 | [cargo](https://github.com/rust-lang/cargo), [Django](https://github.com/django/django), [NumPy](https://github.com/numpy/numpy), [pandas](https://github.com/pandas-dev/pandas), [Rust](https://github.com/rust-lang/rust) and [scikit-learn](https://github.com/scikit-learn/scikit-learn) | MIT or Apache 2.0 (cargo, Rust), BSD 3-Clause (the others) |
| Numbers from the histories of ten programs, in `history/`: no code, and no names of people | 5.13 | The six of chapter 5.12, and [CPython](https://github.com/python/cpython), [Linux](https://github.com/torvalds/linux), [PyTorch](https://github.com/pytorch/pytorch) and [ruff](https://github.com/astral-sh/ruff) | PSF License 2.0 (CPython), GPL 2.0 (Linux), BSD 3-Clause (PyTorch), MIT (ruff), the others as above |
| Numbers from the code of a real backend and from one year of its changes, in `real/`: no code, and no names of people | 6.1 | [crates.io](https://github.com/rust-lang/crates.io), December 28, 2026 | MIT or Apache 2.0 |
| Numbers about 54 caches of Twitter, in `twitter/` | 6.8 | [twitter/cache-trace](https://github.com/twitter/cache-trace), March 2020, by Juncheng Yang, Yao Yue and K. V. Rashmi (OSDI 2020) | CC BY 4.0 |
| Examples of keys and signatures for passkeys, in `w3c.json` | 6.9 | [Web Authentication, Level 3](https://www.w3.org/TR/webauthn-3/), chapter 16, W3C, 2026 | [W3C Software and Document License](https://www.w3.org/copyright/software-license-2023/) |
| Flights from New York in 2013, an excerpt | 12.9 | nycflights13 | CC0 |
| Penguins of the Palmer Archipelago | 12.10 | Horst, Hill and Gorman, palmerpenguins, 2020 | CC0 |
| An electrocardiogram, an excerpt of record 208 | 12.11 | Moody and Mark, MIT-BIH Arrhythmia Database, PhysioNet, through SciPy | ODC-BY 1.0 |
| Returns of the S&P 500 per day | 12.12 | R package MASS | The source names none for the series |
| The Nile, airline passengers, car drivers in Great Britain | 12.13 | Data sets of the language R | Small historical series |
| Electricity demand of Victoria, an excerpt | 12.13 | Australian Energy Market Operator, through the R package tsibbledata | See the source |
| Titles of 1,500 books, in `first_picture.csv` | 12.14 | goodbooks-10k by Zygmunt Zając | CC BY-SA 4.0, also for this file |
| Taxi passengers in New York, an excerpt | 12.15 | Numenta Anomaly Benchmark | MIT |
| Animals and geyser eruptions, two small tables | 12.15 | R packages robustbase and MASS | Published measurements |

The 8,252 tasks of chapter 5.12 are not here, because their licence does not allow changed copies. `estimates.py` loads them from their authors: *SiP Task Effort Estimation*, 2019, Dr Stephen Cullum / Software in Partnership Limited, [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/), [Derek-Jones/SiP_dataset](https://github.com/Derek-Jones/SiP_dataset).

The 24,008 runs and the 246 tasks of chapter 5.13 are not here either, because they come without a licence. `long_tasks.py` and `sixteen.py` load them from their authors, [METR/eval-analysis-public](https://github.com/METR/eval-analysis-public) and [METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs](https://github.com/METR/Measuring-Early-2025-AI-on-Exp-OSS-Devs), and compare them with a saved SHA-256. `long_tasks.csv` holds what we have worked out from them.

The million questions to a cache of Twitter in chapter 6.8 are not here because of their size, 38 megabytes. `trace.py` loads them from [libCacheSim](https://github.com/1a1a11a/libCacheSim), and compares the file with a saved SHA-256. They are a part of the same traces, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The rides of Parts II and III are invented: `make_rides.py` writes them. The other `.csv`, `.json` and `.npz` files next to the programs are results that the programs computed.

If you hold rights in one of these data sets and do not want to see it here, please open an [issue](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai/issues).
