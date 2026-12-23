# 2.9 The Rust ML ecosystem

[Contents](../README.md) · [Part II](README.md) · [← 2.8 Numerical Rust](08-numerical-rust.md) · [2.10 Python and Rust together →](10-python-and-rust-together.md) · [Code](code/)

Chapter [2.8](08-numerical-rust.md) built numerical code from the ground up. This chapter surveys what others have built on top: libraries for classical machine learning, DataFrames, tensors and neural networks, tokenizers, and model inference. For each it repeats a task this guide has already done in Python, on the same data, and compares the answers and the speed. It ends with the most common way the two languages divide the work in practice, training in Python and serving in Rust, and with what Rust's ML libraries still cost compared with Python's. Every program was run on the test machine, and timings are ranges over four runs unless a line says otherwise.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | The map, classical ML with linfa, DataFrames with Polars | Know which Rust library does what, fit scikit-learn-style models in Rust, and query data with the Polars engine from Rust |
| L4 | Candle, Burn, tokenizers | Build and train a small network in two Rust frameworks, and train and run a tokenizer |
| L5 | Train in Python, serve in Rust; choosing | Move a PyTorch model into a Rust program through safetensors or ONNX, and weigh the real costs of Rust's ML ecosystem |

**Prerequisites.** Chapter [2.7](07-rust-from-zero.md) (Rust), the arrays and parallelism layers of chapter [2.8](08-numerical-rust.md), chapter [2.6](06-pytorch.md) (PyTorch), whose fare network is reused here, and the ride data of chapter [2.4](04-tabular-data-tools.md). Part III explains the models themselves; here they are tools.

The environment: Rust 1.100.1 with the 2024 edition; from crates.io, linfa 0.9.0 with its linear, logistic, clustering and trees sub-crates (all built on ndarray 0.16.1), polars 0.55.2, candle-core and candle-nn 0.11.1, burn 0.22.1, tokenizers 0.23.2 and tract-onnx 0.23.11; Python 3.15 with scikit-learn 1.10.0, Polars 2.2.0, PyTorch 2.15.0, tokenizers 0.23.3, safetensors 0.8.0, onnx 1.23.2 and onnxscript 0.7.2 for the Python side. The test machine is the two-core virtual machine of chapter [2.8](08-numerical-rust.md). The code is one cargo package, `rust/ch2_9`: a small library in `src/lib.rs` (file paths, a timer, the loaders for the ride and feature files, and a random number generator) and one program per layer in `src/bin/`. The Rust programs read files the Python scripts write, so the order is: `ch2_6_train.py` for the trained network, `ch2_9_export.py` for the features and the exported model, `ch2_9_tokenizers.py` for the tokenizer, and then `cargo run --release --bin <name>` inside `rust/ch2_9`. The first build compiles 476 crates and took 20 minutes on the test machine; the last layer comes back to that.

## [L3] The map

A good part of the Python ML stack is already Rust underneath. Polars, the DataFrame library of chapter [2.4](04-tabular-data-tools.md), is a Rust engine with a Python interface. Hugging Face's `tokenizers` and `safetensors` packages are thin Python layers over Rust crates of the same names. Ruff, the linter every Python listing in this guide passes, is a Rust program. So the question is rarely "Python or Rust?" but which parts of a project live where.

The Rust libraries this chapter uses, with their Python counterparts:

| Area | Python | Rust crate (version used) | Who maintains it | What to expect |
| --- | --- | --- | --- | --- |
| Classical ML | scikit-learn | `linfa` 0.9.0 and its sub-crates | the rust-ml group | scikit-learn's design (fit, then predict), far fewer models |
| DataFrames | Polars, pandas | `polars` 0.55.2 | pola-rs | The same engine as Python Polars, with a more verbose API |
| Tensors and deep learning | PyTorch | `candle-core` and `candle-nn` 0.11.1 | Hugging Face | A minimal framework, strongest at running existing models |
| Tensors and deep learning | PyTorch, JAX | `burn` 0.22.1 | Tracel AI | A complete framework with many backends: GPUs, CPUs, WebAssembly |
| Tokenizers | `tokenizers` | `tokenizers` 0.23.2 | Hugging Face | The same code as the Python package |
| Model inference | ONNX Runtime | `tract-onnx` 0.23.11 | Sonos | Pure Rust, no native libraries to install |

The repositories are named in each crate's manifest: `huggingface/candle`, `tracel-ai/burn`, `rust-ml/linfa`, `pola-rs/polars`, `huggingface/tokenizers` and `sonos/tract`. Two other names come up often. `ort` wraps Microsoft's ONNX Runtime, a native library that it downloads or links when the program is built; `tract` covers the same ground in pure Rust, which is why this chapter uses it. `smartcore` is a second classical-ML crate. The community index *Are we learning yet?*, whose crate data was refreshed on 23 November 2026, sums up the state of things: Rust is ready for inference and infrastructure, but not yet for research or large-scale training. The layers below measure what that means on this guide's own tasks.

Almost every crate in the table is below version 1.0, and in Rust that is a statement: a 0.x crate may change its interface in any minor release. Two such changes met this chapter while it was being written. linfa 0.9 is built on ndarray 0.16, while Burn and chapter [2.8](08-numerical-rust.md) use ndarray 0.17, so one program contains two incompatible `Array2` types, and an array cannot pass from one library to the other without copying. And Burn 0.22 has a tensor type `Tensor<2>`, with the backend chosen at run time through the device, where earlier releases used `Tensor<B, 2>`, generic over a backend type `B`; it also deprecates its ndarray backend in favour of a new pure-Rust one called Flex. Tutorials written for the older interface no longer match. The last layer comes back to what this costs.

## [L3] Classical machine learning with linfa

linfa follows scikit-learn's design, translated into Rust types. A model starts as a set of hyperparameters (`LinearRegression::new().with_intercept(false)`, `DecisionTree::params().max_depth(Some(8))`). Calling `fit` with a `Dataset`, which pairs an ndarray of records with an array of targets, checks the hyperparameters and returns a *fitted* model, a different type from the parameters, so a model cannot be used before it is fitted. The fitted model's `predict` takes records and returns predictions, and classification results have a `confusion_matrix` with `accuracy()`. Each algorithm family is its own crate: `linfa-linear`, `linfa-logistic`, `linfa-clustering`, `linfa-trees` and others.

The program `src/bin/linfa.rs` fits four models to the million rides, training on the first 800,000 and testing on the last 200,000: the per-city tariff regression of chapter [2.8](08-numerical-rust.md), a logistic regression that guesses whether a ride is in Madrid from its distance and fare, k-means with six clusters on distance and duration, and a decision tree that guesses the city. The rides are loaded into plain `Vec`s by `src/lib.rs` and turned into ndarray 0.16 arrays, the version linfa uses.

```rust
//! Chapter 2.9, layer 2: classical machine learning with linfa, on the million rides.

use ch2_9::{RIDES, load_rides, timed_ms};
use linfa::prelude::*;
use linfa_clustering::KMeans;
use linfa_linear::LinearRegression;
use linfa_logistic::LogisticRegression;
use linfa_trees::DecisionTree;
use ndarray::{Array1, Array2, Axis, s};

const N_TRAIN: usize = 800_000;

/// Rescales each column with the mean and standard deviation of the first `rows` rows.
fn standardize(x: &Array2<f64>, rows: usize) -> Array2<f64> {
    let head = x.slice(s![..rows, ..]);
    let (mean, std) = (
        head.mean_axis(Axis(0)).unwrap(),
        head.std_axis(Axis(0), 0.0),
    );
    (x - &mean) / &std
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let r = load_rides(RIDES)?;
    let n = r.fare.len();
    let mut cities: Vec<&str> = Vec::new(); // first-seen order
    for c in &r.city {
        if !cities.contains(&c.as_str()) {
            cities.push(c);
        }
    }
    let k = cities.len();
    let city: Vec<usize> = r
        .city
        .iter()
        .map(|c| cities.iter().position(|x| x == c).unwrap())
        .collect();
    let fare = Array1::from(r.fare.clone());

    // 1. Linear regression: an indicator and indicator x distance per city, no intercept.
    let x_lin = Array2::from_shape_fn((n, 2 * k), |(i, j)| match (city[i] == j % k, j < k) {
        (false, _) => 0.0,
        (true, true) => 1.0,
        (true, false) => r.distance[i],
    });
    let train = Dataset::new(
        x_lin.slice(s![..N_TRAIN, ..]).to_owned(),
        fare.slice(s![..N_TRAIN]).to_owned(),
    );
    let (ms, lin) = timed_ms(|| LinearRegression::new().with_intercept(false).fit(&train));
    let lin = lin?;
    let pred = lin.predict(&x_lin.slice(s![N_TRAIN.., ..]));
    let test_y = fare.slice(s![N_TRAIN..]);
    let ss_res = (&pred - &test_y).mapv(|e| e * e).sum();
    let ss_tot = test_y.mapv(|y| (y - test_y.mean().unwrap()).powi(2)).sum();
    println!(
        "1. linear regression: {ms:.0} ms, test R^2 {:.4}",
        1.0 - ss_res / ss_tot
    );
    for (i, c) in cities.iter().enumerate() {
        println!(
            "   {c:<9} base {:.3}, per km {:.4}",
            lin.params()[i],
            lin.params()[k + i]
        );
    }

    // 2. Logistic regression: is the ride in Madrid, from standardized distance and fare?
    let x2 = standardize(
        &Array2::from_shape_fn(
            (n, 2),
            |(i, j)| if j == 0 { r.distance[i] } else { r.fare[i] },
        ),
        N_TRAIN,
    );
    let madrid = cities.iter().position(|c| *c == "Madrid").unwrap();
    let y2: Array1<bool> = city.iter().map(|&c| c == madrid).collect();
    let train = Dataset::new(
        x2.slice(s![..N_TRAIN, ..]).to_owned(),
        y2.slice(s![..N_TRAIN]).to_owned(),
    );
    let test = Dataset::new(
        x2.slice(s![N_TRAIN.., ..]).to_owned(),
        y2.slice(s![N_TRAIN..]).to_owned(),
    );
    let (ms, logit) = timed_ms(|| {
        LogisticRegression::default()
            .max_iterations(200)
            .fit(&train)
    });
    let acc = logit?.predict(&test).confusion_matrix(&test)?.accuracy();
    let base = test.targets().iter().filter(|&&m| m).count() as f64 / test.nsamples() as f64;
    println!("2. logistic regression: {ms:.0} ms, test accuracy {acc:.4}, base rate {base:.4}");

    // 3. k-means, k = 6, on standardized distance and duration; one run, as in scikit-learn.
    let x3 = standardize(
        &Array2::from_shape_fn(
            (n, 2),
            |(i, j)| if j == 0 { r.distance[i] } else { r.duration[i] },
        ),
        n,
    );
    let data = DatasetBase::from(x3.clone());
    let (ms, km) = timed_ms(|| KMeans::params(6).n_runs(1).fit(&data));
    let km = km?;
    let member = km.predict(&x3);
    let inertia: f64 = x3
        .rows()
        .into_iter()
        .zip(member.iter())
        .map(|(p, &m)| (&p - &km.centroids().row(m)).mapv(|d| d * d).sum())
        .sum();
    println!("3. k-means: {ms:.0} ms, inertia {inertia:.1}");

    // 4. Decision tree: which city, from distance and fare?
    let y4 = Array1::from(city.clone());
    let train = Dataset::new(
        x2.slice(s![..N_TRAIN, ..]).to_owned(),
        y4.slice(s![..N_TRAIN]).to_owned(),
    );
    let test = Dataset::new(
        x2.slice(s![N_TRAIN.., ..]).to_owned(),
        y4.slice(s![N_TRAIN..]).to_owned(),
    );
    let (ms, tree) = timed_ms(|| DecisionTree::params().max_depth(Some(8)).fit(&train));
    let acc = tree?.predict(&test).confusion_matrix(&test)?.accuracy();
    println!("4. decision tree, depth 8: {ms:.0} ms, test accuracy {acc:.4}");
    Ok(())
}
```

Output of `cargo run --release --bin linfa` (run 4 of 4):

```text
1. linear regression: 594 ms, test R^2 0.9491
   Madrid    base 3.500, per km 1.1005
   Porto     base 3.003, per km 0.8994
   Seville   base 2.896, per km 0.8508
   Lisbon    base 3.250, per km 0.9501
   Valencia  base 3.103, per km 0.9198
2. logistic regression: 881 ms, test accuracy 0.8187, base rate 0.3496
3. k-means: 4024 ms, inertia 203169.6
4. decision tree, depth 8: 1869 ms, test accuracy 0.4826
```

The same four models in scikit-learn 1.10.0, from `ch2_9_sklearn.py` (the imports and the timing helper are in the file):

```python
rides = pl.read_csv(
    "data/rides.csv", columns=["city", "distance_km", "duration_min", "fare_eur"]
)
# The cities in the order they first appear, as in the Rust program.
cities = rides["city"].unique(maintain_order=True).to_list()
city = rides["city"].to_numpy()
d = rides["distance_km"].to_numpy()
t_min = rides["duration_min"].to_numpy()
fare = rides["fare_eur"].to_numpy()
n_train = 800_000

# 1. Linear regression: an indicator and indicator x distance per city, no intercept.
onehot = np.stack([(city == c).astype(float) for c in cities], axis=1)
x_lin = np.hstack([onehot, onehot * d[:, None]])
ms, lin = timed(
    lambda: LinearRegression(fit_intercept=False).fit(x_lin[:n_train], fare[:n_train])
)
r2 = lin.score(x_lin[n_train:], fare[n_train:])
print(f"1. linear regression: {ms:.0f} ms, test R^2 {r2:.4f}")
for i, c in enumerate(cities):
    print(f"   {c:<9} base {lin.coef_[i]:.3f}, per km {lin.coef_[len(cities) + i]:.4f}")

# 2. Logistic regression: is the ride in Madrid, from standardized distance and fare?
x2 = np.column_stack([d, fare])
x2 = (x2 - x2[:n_train].mean(0)) / x2[:n_train].std(0)
y2 = city == "Madrid"
ms, logit = timed(
    lambda: LogisticRegression(max_iter=200).fit(x2[:n_train], y2[:n_train])
)
acc = logit.score(x2[n_train:], y2[n_train:])
print(
    f"2. logistic regression: {ms:.0f} ms, test accuracy {acc:.4f}, base rate {y2[n_train:].mean():.4f}"
)

# 3. k-means, k = 6, on standardized distance and duration.
x3 = np.column_stack([d, t_min])
x3 = (x3 - x3.mean(0)) / x3.std(0)
ms, km = timed(lambda: KMeans(n_clusters=6, n_init=1, random_state=0).fit(x3))
print(f"3. k-means: {ms:.0f} ms, {km.n_iter_} iterations, inertia {km.inertia_:.1f}")

# 4. Decision tree: which city, from distance and fare?
ms, tree = timed(
    lambda: DecisionTreeClassifier(max_depth=8, random_state=0).fit(
        x2[:n_train], city[:n_train]
    )
)
print(
    f"4. decision tree, depth 8: {ms:.0f} ms, test accuracy {tree.score(x2[n_train:], city[n_train:]):.4f}"
)
```

```text
1. linear regression: 172 ms, test R^2 0.9491
   Madrid    base 3.500, per km 1.1005
   Porto     base 3.003, per km 0.8994
   Seville   base 2.896, per km 0.8508
   Lisbon    base 3.250, per km 0.9501
   Valencia  base 3.103, per km 0.9198
2. logistic regression: 415 ms, test accuracy 0.8187, base rate 0.3496
3. k-means: 460 ms, 46 iterations, inertia 203262.1
4. decision tree, depth 8: 1768 ms, test accuracy 0.4836
```

**Reading it.** The two libraries agree on every answer. The tariff regression gave identical coefficients to the printed precision and the same R² of 0.9491; the logistic regression reached the same test accuracy, 0.8187, against a base rate of 0.35 for always answering "not Madrid"; k-means ended at almost the same inertia, linfa's slightly lower; and the decision trees scored 0.4826 and 0.4836, a hard task since the five cities' tariffs overlap. The fitting times over four runs, with each library free to use both cores:

| Model | linfa 0.9.0 | scikit-learn 1.10.0 |
| --- | --- | --- |
| Linear regression, 800,000 × 10 | 366–739 ms | 160–183 ms |
| Logistic regression | 705–881 ms | 415–508 ms |
| k-means, 1,000,000 points, k = 6 | 4,024–4,309 ms | 460–585 ms |
| Decision tree, depth 8 | 1,869–3,214 ms | 1,732–2,135 ms |

Rust did not make these faster. scikit-learn's heavy loops are already compiled C and Cython with BLAS and OpenMP underneath; linfa's default build is pure Rust and its linear algebra is less tuned. The decision tree, mostly comparisons and sorting, came closest, with scikit-learn ahead by the midpoints but the two ranges overlapping; linfa's times swung the most between runs, from 1.9 to 3.2 s. k-means is the outlier, seven to nine times slower: linfa uses a different algorithm (Hamerly's accelerated variant, by its own documentation) and runs ten restarts unless told otherwise, as `n_runs(1)` does here; the other differences in initialization and stopping were not investigated.

The case for linfa is therefore not speed. It is having classical models inside a Rust program without a Python runtime: a service that clusters or scores data where it already lives, a command-line tool, an embedded device. For exploratory work scikit-learn remains far ahead in the number of models, in documentation and in tooling.

## [L3] DataFrames with Polars from Rust

Polars is written in Rust, and the Python package of chapter [2.4](04-tabular-data-tools.md) is a binding to it, so from Rust the same engine is an ordinary dependency. The interface has the same lazy design, scan, describe the query with expressions, collect, spelled in Rust: an expression is built from functions such as `col` and `lit` and methods such as `eq`, `gt` and `and`, where Python overloads `==`, `>` and `&`. The crate is also split into feature flags to keep compile times down, and a method whose feature is off does not exist: `.str()` needed the `strings` feature, and turning it on recompiled 17 Polars crates in 9 minutes 42 seconds.

`src/bin/polars.rs` asks chapter [2.4](04-tabular-data-tools.md)'s question of the million rides, the ride count and mean fare per city for card rides over 5 km in March, three ways with Polars and once with a plain loop:

```rust
//! Chapter 2.9, layer 3: Polars from Rust. The question of chapter 2.4, asked three ways:
//! ride count and mean fare per city, for card rides over 5 km in March.

use ch2_9::{RIDES, timed_ms};

// With `--features jemalloc`, every allocation in this program goes through jemalloc.
#[cfg(feature = "jemalloc")]
#[global_allocator]
static GLOBAL: tikv_jemallocator::Jemalloc = tikv_jemallocator::Jemalloc;
use polars::prelude::*;
use std::collections::BTreeMap;

fn question(frame: LazyFrame) -> LazyFrame {
    frame
        .filter(
            col("payment")
                .eq(lit("card"))
                .and(col("distance_km").gt(lit(5)))
                .and(col("start").dt().month().eq(lit(3))),
        )
        .group_by([col("city")])
        .agg([
            len().alias("rides"),
            col("fare_eur").mean().alias("mean_fare"),
        ])
        .sort(["city"], Default::default())
}

/// Scan the CSV, letting Polars guess which columns hold dates.
fn scan() -> PolarsResult<LazyFrame> {
    LazyCsvReader::new(PlRefPath::from(RIDES))
        .with_try_parse_dates(true)
        .finish()
}

/// Scan the CSV and parse `start` with the format stated, as chapter 2.4 did.
fn scan_with_format() -> PolarsResult<LazyFrame> {
    let format = StrptimeOptions {
        format: Some("%Y-%m-%d %H:%M:%S".into()),
        ..Default::default()
    };
    Ok(LazyCsvReader::new(PlRefPath::from(RIDES))
        .finish()?
        .with_column(
            col("start")
                .str()
                .to_datetime(None, None, format, lit("raise")),
        ))
}

/// The same question with no library: split each line, keep what matches, add it up.
fn by_hand() -> std::io::Result<BTreeMap<String, (u32, f64)>> {
    let text = std::fs::read_to_string(RIDES)?;
    let mut out: BTreeMap<String, (u32, f64)> = BTreeMap::new();
    for line in text.lines().skip(1) {
        let f: Vec<&str> = line.split(',').collect();
        let (city, start, km, fare, pay) = (f[1], f[2], f[3], f[5], f[6]);
        if pay == "card" && &start[5..7] == "03" && km.parse::<f64>().unwrap_or(0.0) > 5.0 {
            let e = out.entry(city.to_string()).or_default();
            e.0 += 1;
            e.1 += fare.parse::<f64>().unwrap_or(f64::NAN);
        }
    }
    Ok(out)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let allocator = if cfg!(feature = "jemalloc") {
        "jemalloc"
    } else {
        "system"
    };
    println!("0. allocator: {allocator}");
    println!("1. optimized plan:\n{}", question(scan()?).explain(true)?);
    let df = question(scan()?).collect()?;
    println!("2. result:\n{df}");

    let best = |f: &dyn Fn()| (0..5).map(|_| timed_ms(f).0).fold(f64::INFINITY, f64::min);
    let lazy = best(&|| {
        question(scan().unwrap()).collect().unwrap();
    });
    let formatted = best(&|| {
        question(scan_with_format().unwrap()).collect().unwrap();
    });
    let eager = best(&|| {
        let all = scan().unwrap().collect().unwrap(); // read every column of every row first
        question(all.lazy()).collect().unwrap();
    });
    let hand = best(&|| {
        by_hand().unwrap();
    });
    println!("3. best of 5: lazy {lazy:.0} ms, lazy with the date format {formatted:.0} ms,");
    println!("   read everything then query {eager:.0} ms, by hand {hand:.0} ms");
    let h = by_hand()?;
    let madrid = h.get("Madrid").map(|(n, s)| (*n, s / *n as f64)).unwrap();
    println!(
        "   by hand, Madrid: {} rides, mean fare {:.2}",
        madrid.0, madrid.1
    );
    Ok(())
}
```

The program was built three ways: the default build; with `--features jemalloc`, which swaps in the jemalloc memory allocator through the `#[global_allocator]` lines at the top; and with jemalloc and `RUSTFLAGS="-C target-cpu=native"` in a separate target directory, `target-native`. Output of the last (run 4 of 4):

```text
0. allocator: jemalloc
1. optimized plan:
SORT BY [col("city")]
  AGGREGATE[maintain_order: false]
    [len().alias("rides"), col("fare_eur").mean().alias("mean_fare")] BY [col("city")]
    FROM
    simple π 2/2 ["city", "fare_eur"]
      Csv SCAN [../../python/data/rides.csv]
      PROJECT 5/8 COLUMNS
      SELECTION: ((col("distance_km") > 5.0) & (col("payment") == "card")) & (col("start").dt.month() == 3)
      ESTIMATED ROWS: 1109058
2. result:
shape: (5, 3)
┌──────────┬───────┬───────────┐
│ city     ┆ rides ┆ mean_fare │
│ ---      ┆ ---   ┆ ---       │
│ str      ┆ u32   ┆ f64       │
╞══════════╪═══════╪═══════════╡
│ Lisbon   ┆ 12849 ┆ 10.035811 │
│ Madrid   ┆ 14978 ┆ 11.341931 │
│ Porto    ┆ 6334  ┆ 9.438151  │
│ Seville  ┆ 4274  ┆ 8.985323  │
│ Valencia ┆ 4315  ┆ 9.666549  │
└──────────┴───────┴───────────┘
3. best of 5: lazy 995 ms, lazy with the date format 145 ms,
   read everything then query 915 ms, by hand 163 ms
   by hand, Madrid: 14978 rides, mean fare 11.34
```

The Python side, `ch2_9_polars.py`, asks the same question and also tries each of Polars' engines, the default `auto` and the two it chooses between:

```python
"""Chapter 2.9, layer 3: the Python Polars side of src/bin/polars.rs, on the same CSV."""

import time
from typing import Literal

import polars as pl

Engine = Literal["auto", "in-memory", "streaming"]

WANTED = (
    (pl.col("payment") == "card")
    & (pl.col("distance_km") > 5)
    & (pl.col("start").dt.month() == 3)
)


def question(frame: pl.LazyFrame, engine: Engine = "auto") -> pl.DataFrame:
    aggs = {"rides": pl.len(), "mean_fare": pl.col("fare_eur").mean()}
    query = frame.filter(WANTED).group_by("city").agg(**aggs).sort("city")
    return query.collect(engine=engine)


def scan() -> pl.LazyFrame:
    return pl.scan_csv("data/rides.csv", try_parse_dates=True)


def scan_with_format() -> pl.LazyFrame:
    start = pl.col("start").str.to_datetime("%Y-%m-%d %H:%M:%S")
    return pl.scan_csv("data/rides.csv").with_columns(start)


print(question(scan()))
engines: tuple[Engine, ...] = ("auto", "in-memory", "streaming")
for engine in engines:
    for name, frame in [
        ("dates guessed", scan),
        ("date format given", scan_with_format),
    ]:
        times = []
        for _ in range(5):
            t = time.perf_counter()
            question(frame(), engine)
            times.append((time.perf_counter() - t) * 1e3)
        print(f"best of 5, {engine} engine, {name}: {min(times):.0f} ms")
print(f"Polars {pl.__version__}, {pl.thread_pool_size()} threads")
```

Its output after the table, which is the same as Rust's (run 4 of 4):

```text
best of 5, auto engine, dates guessed: 376 ms
best of 5, auto engine, date format given: 60 ms
best of 5, in-memory engine, dates guessed: 366 ms
best of 5, in-memory engine, date format given: 66 ms
best of 5, streaming engine, dates guessed: 358 ms
best of 5, streaming engine, date format given: 59 ms
Polars 2.2.0, 2 threads
```

**Reading it.** Both languages produced the same table, to the last digit, and the plain loop agreed on Madrid. The optimized plan shows what the lazy interface buys: only 5 of the 8 columns are read (`PROJECT 5/8 COLUMNS`), and the filter runs inside the CSV scan (`SELECTION`), so rows that fail it never reach a frame. (`ESTIMATED ROWS` is a guess from the file size; the file holds a million rides.) Over four runs of each build:

| Build | Dates guessed | Date format given | Read all, then query | By hand |
| --- | --- | --- | --- | --- |
| Rust, default build | 886–989 ms | 189–207 ms | 915–1,041 ms | 144–147 ms |
| Rust, jemalloc | 920–1,012 ms | 191–201 ms | 940–1,017 ms | 153–162 ms |
| Rust, jemalloc and `target-cpu=native` | 963–1,011 ms | 134–152 ms | 915–1,010 ms | 163–169 ms |
| Python Polars 2.2.0, all three engines | 349–507 ms | 53–72 ms |  |  |

Three things stand out. First, as in chapter [2.4](04-tabular-data-tools.md), letting Polars guess which columns hold dates was by far the largest cost, four to eight times the query with the format stated, in both languages; with dates guessed, reading every column first cost no more than the lazy query, because parsing `start` dominated either way. Second, the plain loop, on one thread, took 144 to 169 ms in every build, faster than Rust Polars with the format given in the default and jemalloc builds; only the native build of Polars beat it. It gets there by a shortcut: it reads the month as characters 5 and 6 of the text, which is right only because every date in this file has the same format. A library has to handle the files that do not.

Third, Python Polars beat Rust Polars, 1.9 to 2.9 times against the best Rust build with the date format given, although both are the same engine. The installed wheel shows why the comparison is less even than it looks. Its library, `_polars_runtime.abi3.so`, was compiled by a nightly Rust compiler (1.100.0-nightly) and contains jemalloc; the wheel's `build_feature_flags.py` lists the processor features it was compiled for, up to AVX2 and FMA; and it contains Polars crates, such as `polars-defs`, that are not on crates.io, where 0.55.2 is the newest release, so it runs code the published crate does not have. The engine is not the explanation: Python's in-memory and streaming engines took the same time to within the noise. jemalloc, which the Polars documentation recommends because allocation can change run times by up to about 25 percent, changed little here, and compiling for this processor took the date-format query from 191–201 ms to 134–152 ms; the nightly-only features that the same documentation recommends for the best performance could not be tried with this environment's stable compiler. In practice, Python Polars is both the easier and the faster way to use this engine. Polars from Rust earns its place when the program is in Rust anyway, and then it should be built as its documentation recommends, and measured.

## [L4] Tensors and training with Candle

Candle is Hugging Face's minimalist ML framework. Its `candle-core` crate has a `Tensor` type that looks much like PyTorch's: a shape, a data type (`F32`, `BF16`, ...) and a device (the CPU, a CUDA GPU, or Apple's Metal). Tensors are reference-counted handles, so cloning one is cheap and does not copy the data. Almost every operation returns a `Result`, so a shape mismatch is an error value the caller handles with `?`. Gradients come from `backward()` on a scalar result, which returns a `GradStore` mapping each trainable `Var` to its gradient. The `candle-nn` crate adds layers (`Linear`, embeddings, normalization), losses and optimizers. A `VarBuilder` creates each layer's weights under a dotted name such as `0.weight`, and that naming is what lets Candle load weights saved by PyTorch, the subject of the deployment layer.

The program `src/bin/candle.rs` tries tensors and gradients, then trains chapter [2.6](06-pytorch.md)'s fare network: the same eight features (two standardized numbers, five city flags and a card flag, written out by `ch2_9_export.py`), the same 8-32-32-1 architecture with ReLU, AdamW with a learning rate of 3×10⁻³, batches of 256 and 20 epochs over 50,000 rows.

```rust
//! Chapter 2.9, layer 4: tensors, automatic differentiation and training with Candle.

use candle_core::{DType, Device, Tensor, Var};
use candle_nn::{AdamW, Linear, Module, Optimizer, ParamsAdamW, VarBuilder, VarMap, linear, loss};
use ch2_9::{FEATURES, SplitMix64, load_features, timed_ms};

/// The network of chapter 2.6: 8 inputs, two hidden layers of 32, one output.
/// The names "0", "2" and "4" match PyTorch's nn.Sequential, for the deployment layer.
struct Mlp {
    l1: Linear,
    l2: Linear,
    l3: Linear,
}

impl Mlp {
    fn new(vb: VarBuilder) -> candle_core::Result<Self> {
        Ok(Mlp {
            l1: linear(8, 32, vb.pp("0"))?,
            l2: linear(32, 32, vb.pp("2"))?,
            l3: linear(32, 1, vb.pp("4"))?,
        })
    }
}

impl Module for Mlp {
    fn forward(&self, x: &Tensor) -> candle_core::Result<Tensor> {
        let h = self.l1.forward(x)?.relu()?;
        let h = self.l2.forward(&h)?.relu()?;
        self.l3.forward(&h)
    }
}

fn rmse(model: &Mlp, x: &Tensor, y: &Tensor) -> candle_core::Result<f32> {
    loss::mse(&model.forward(x)?, y)?.sqrt()?.to_scalar::<f32>()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dev = Device::Cpu;

    // 1. Tensors: a shape, a dtype, a device; shape errors are values, not crashes.
    let a = Tensor::new(&[[1f32, 2., 3.], [4., 5., 6.]], &dev)?;
    let b = Tensor::new(&[10f32, 20., 30.], &dev)?;
    println!(
        "1. a: shape {:?}, dtype {:?}, device {:?}",
        a.dims(),
        a.dtype(),
        a.device()
    );
    println!("   a + b, broadcast:\n{}", a.broadcast_add(&b)?);
    println!("   a @ a.T:\n{}", a.matmul(&a.t()?)?);
    match a.matmul(&a) {
        Ok(_) => println!("   a @ a: no error?"),
        Err(e) => println!("   a @ a: Err({e})"),
    }

    // 2. Automatic differentiation: the gradient of sum(w^2) is 2w.
    let w = Var::new(&[1f32, -2., 3.], &dev)?;
    let grads = w.as_tensor().sqr()?.sum_all()?.backward()?;
    println!(
        "2. gradient of sum(w^2) at w = [1, -2, 3]: {}",
        grads.get(&w).unwrap()
    );

    // 3. Train chapter 2.6's network on the same features.
    let f = load_features(FEATURES)?;
    let (mut xtr, mut ytr, mut xva, mut yva) = (vec![], vec![], vec![], vec![]);
    for ((x, &y), &t) in f.x.iter().zip(&f.fare).zip(&f.train) {
        if t {
            xtr.extend_from_slice(x);
            ytr.push(y);
        } else {
            xva.extend_from_slice(x);
            yva.push(y);
        }
    }
    let (ntr, nva) = (ytr.len(), yva.len());
    let xtr = Tensor::from_vec(xtr, (ntr, 8), &dev)?;
    let ytr = Tensor::from_vec(ytr, (ntr, 1), &dev)?;
    let xva = Tensor::from_vec(xva, (nva, 8), &dev)?;
    let yva = Tensor::from_vec(yva, (nva, 1), &dev)?;

    // Candle cannot seed its CPU random generator (set_seed returns an error), so for a fair
    // comparison the network starts from the weights PyTorch drew with seed 0.
    let mut varmap = VarMap::new();
    let model = Mlp::new(VarBuilder::from_varmap(&varmap, DType::F32, &dev))?;
    varmap.load("../../python/models/fare_mlp_init.safetensors")?;
    let n_params: usize = varmap.all_vars().iter().map(|v| v.elem_count()).sum();
    println!("3. {ntr} training rows, {nva} validation rows, {n_params} parameters");
    println!(
        "   dev.set_seed(0) succeeded: {}; starting from PyTorch's seed-0 weights",
        dev.set_seed(0).is_ok()
    );
    // Candle's AdamW defaults match PyTorch's (weight decay 0.01); only the rate differs.
    let params = ParamsAdamW {
        lr: 3e-3,
        ..Default::default()
    };
    let mut opt = AdamW::new(varmap.all_vars(), params)?;
    let mut rng = SplitMix64::new(0);
    let mut order: Vec<u32> = (0..ntr as u32).collect();
    let mut train_ms = 0.0; // training only; the RMSE checks are not timed
    for epoch in 1..=20 {
        rng.shuffle(&mut order);
        let (ms, done) = timed_ms(|| -> candle_core::Result<()> {
            for batch in order.chunks(256) {
                let idx = Tensor::from_slice(batch, batch.len(), &dev)?;
                let pred = model.forward(&xtr.index_select(&idx, 0)?)?;
                let l = loss::mse(&pred, &ytr.index_select(&idx, 0)?)?;
                opt.backward_step(&l)?; // gradients, then one AdamW update
            }
            Ok(())
        });
        done?;
        train_ms += ms;
        if [1, 5, 10, 20].contains(&epoch) {
            println!(
                "   epoch {epoch:>2}: train RMSE {:.3}, validation RMSE {:.3} euros",
                rmse(&model, &xtr, &ytr)?,
                rmse(&model, &xva, &yva)?
            );
        }
    }
    println!("   training for 20 epochs took {:.2} s", train_ms / 1e3);
    Ok(())
}
```

Output of `RUST_BACKTRACE=0 cargo run --release --bin candle` (run 4 of 4; without `RUST_BACKTRACE=0`, Candle attaches a backtrace to every error it prints):

```text
1. a: shape [2, 3], dtype F32, device Cpu
   a + b, broadcast:
[[11., 22., 33.],
 [14., 25., 36.]]
Tensor[[2, 3], f32]
   a @ a.T:
[[14., 32.],
 [32., 77.]]
Tensor[[2, 2], f32]
   a @ a: Err(shape mismatch in matmul, lhs: [2, 3], rhs: [2, 3])
2. gradient of sum(w^2) at w = [1, -2, 3]: [ 2., -4.,  6.]
Tensor[[3], f32]
3. 50000 training rows, 10000 validation rows, 1377 parameters
   dev.set_seed(0) succeeded: false; starting from PyTorch's seed-0 weights
   epoch  1: train RMSE 0.560, validation RMSE 0.565 euros
   epoch  5: train RMSE 0.505, validation RMSE 0.510 euros
   epoch 10: train RMSE 0.505, validation RMSE 0.512 euros
   epoch 20: train RMSE 0.503, validation RMSE 0.511 euros
   training for 20 epochs took 1.41 s
```

The same run with `RAYON_NUM_THREADS=1`, which limits Candle's CPU kernels to one thread, ended identically and took 0.80 s. The PyTorch baseline is the last part of `ch2_9_export.py`, which retrains the network from the same seed-0 weights with the same batch size and optimizer:

```python
def train(threads: int) -> tuple[float, float]:
    torch.set_num_threads(threads)
    torch.manual_seed(0)
    net = make_model()
    opt = torch.optim.AdamW(net.parameters(), lr=3e-3)
    xtr, ytr = X[:50_000], torch.from_numpy(target[:50_000]).unsqueeze(1)
    g = torch.Generator().manual_seed(0)
    start = time.perf_counter()
    for _ in range(20):
        for idx in torch.randperm(50_000, generator=g).split(256):
            opt.zero_grad()
            loss = nn.functional.mse_loss(net(xtr[idx]), ytr[idx])
            loss.backward()
            opt.step()
    secs = time.perf_counter() - start
    with torch.no_grad():
        val = float(nn.functional.mse_loss(net(xva), yva).sqrt())
    return secs, val
```

```text
5. PyTorch training, 1 thread(s): 20 epochs in 1.88 s, validation RMSE 0.5079
5. PyTorch training, 2 thread(s): 20 epochs in 2.42 s, validation RMSE 0.5077
```

**Reading it.** The basics behave like PyTorch's, with Rust's error handling: broadcasting added the row to both rows, `a.t()` is a transposed view, and the impossible product came back as an `Err` naming both shapes instead of raising an exception. The gradient of Σw² is 2w, as it should be.

Training reached a validation RMSE of 0.511 euros, against 0.508 for PyTorch and 0.507 for the best possible per-city linear model of chapter [2.6](06-pytorch.md), so the network learned the fares to within the noise of the data. The small differences come from the shuffling order, which each program draws with its own generator. Over four runs, Candle trained in 1.35 to 1.41 s with its default two threads and in 0.80 to 0.82 s with one, against 1.72 to 1.88 s for PyTorch with one thread. Small networks are dominated by the fixed cost of each operation rather than by arithmetic, so a lean Rust framework can beat PyTorch's heavier dispatcher, and a second thread only adds coordination: Candle took 65 to 76% longer with two threads than with one, and PyTorch, at 1.98 to 2.42 s, was slower with two as well. The deployment layer finds the same effect, larger, for single predictions.

One gap showed up. `Device::Cpu.set_seed(0)` returned an error: Candle 0.11 cannot seed its CPU random-number generator, so a network initialized by Candle on the CPU starts from different weights on every run. The program sidesteps it by loading the weights PyTorch drew with seed 0 (`fare_mlp_init.safetensors`), which also makes Candle and PyTorch start from the same point. For reproducible research that is a real limitation; for running models trained elsewhere, Candle's main use, it does not matter.

## [L4] Burn

Burn, from Tracel AI, aims to be a complete deep-learning framework in Rust: tensors, automatic differentiation, layers, optimizers, a training loop with metrics, model storage, and one model code that runs on CUDA, ROCm, Metal, Vulkan, WebGPU, CPUs and WebAssembly. Its design differs from Candle's in three ways that show in code:

- **The rank is in the type.** A `Tensor<2>` is a matrix and a `Tensor<1, Int>` a vector of integers. Passing a matrix where a vector is expected fails to compile; a wrong length along an axis is still found only while running, and Burn reports it by panicking, where Candle returns an error.
- **The backend is a property of the device.** `Device::flex()` is Burn's pure-Rust CPU backend, `Device::cuda(0)` a GPU, each enabled by a Cargo feature, and `.autodiff()` turns on gradient recording for the tensors created on that device. The same `Mlp` runs on any of them.
- **Modules are values.** Deriving `Module` on a struct makes its parameters visible to optimizers, saving and device moves. An optimizer step consumes the module and returns the updated one, `model = opt.step(lr, model, grads)`, in place of PyTorch's in-place update.

The program `src/bin/burn.rs` repeats the Candle layer's steps with Burn 0.22.1 on the Flex backend:

```rust
//! Chapter 2.9, layer 5: tensors, autodiff and the same network in Burn.

use burn::nn::{Linear, LinearConfig, Relu};
use burn::optim::{AdamWConfig, GradientsParams};
use burn::prelude::*;
use burn::tensor::{Int, TensorData};
use ch2_9::{FEATURES, SplitMix64, load_features, timed_ms};

/// The network of chapter 2.6. Deriving `Module` makes its parameters visible to the
/// optimizer, to saving and loading, and to moving between devices.
#[derive(Module, Debug)]
struct Mlp {
    l1: Linear,
    l2: Linear,
    l3: Linear,
    act: Relu,
}

impl Mlp {
    fn new(device: &Device) -> Self {
        Mlp {
            l1: LinearConfig::new(8, 32).init(device),
            l2: LinearConfig::new(32, 32).init(device),
            l3: LinearConfig::new(32, 1).init(device),
            act: Relu::new(),
        }
    }

    fn forward(&self, x: Tensor<2>) -> Tensor<2> {
        let h = self.act.forward(self.l1.forward(x));
        let h = self.act.forward(self.l2.forward(h));
        self.l3.forward(h)
    }
}

fn rmse(model: &Mlp, x: &Tensor<2>, y: &Tensor<2>) -> f32 {
    let mse = (model.forward(x.clone()) - y.clone()).powi_scalar(2).mean();
    mse.sqrt().into_data().as_slice::<f32>().expect("f32 data")[0]
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // The pure-Rust CPU backend, with gradients recorded for tensors made on it.
    let device = Device::flex().autodiff();
    device.seed(0);

    // 1. Tensors: the rank is part of the type, Tensor<2>; shapes are checked when it runs.
    let a = Tensor::<2>::from_floats([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], &device);
    println!(
        "1. a: shape {:?}\n{}",
        a.dims(),
        a.clone().matmul(a.clone().transpose())
    );
    let bad = std::panic::catch_unwind(|| a.clone().matmul(a.clone()));
    println!(
        "   a @ a with shapes [2, 3] and [2, 3] panicked: {}",
        bad.is_err()
    );

    // 2. Automatic differentiation: the gradient of sum(w^2) is 2w.
    let w = Tensor::<1>::from_floats([1.0, -2.0, 3.0], &device).require_grad();
    let grads = w.clone().powi_scalar(2).sum().backward();
    println!(
        "2. gradient of sum(w^2) at w = [1, -2, 3]: {}",
        w.grad(&grads).expect("gradient")
    );

    // 3. Train the network on the features of chapter 2.6.
    let f = load_features(FEATURES)?;
    let (mut xtr, mut ytr, mut xva, mut yva) = (vec![], vec![], vec![], vec![]);
    for ((x, &y), &t) in f.x.iter().zip(&f.fare).zip(&f.train) {
        if t {
            xtr.extend_from_slice(x);
            ytr.push(y);
        } else {
            xva.extend_from_slice(x);
            yva.push(y);
        }
    }
    let (ntr, nva) = (ytr.len(), yva.len());
    let xtr = Tensor::<2>::from_data(TensorData::new(xtr, [ntr, 8]), &device);
    let ytr = Tensor::<2>::from_data(TensorData::new(ytr, [ntr, 1]), &device);
    let xva = Tensor::<2>::from_data(TensorData::new(xva, [nva, 8]), &device);
    let yva = Tensor::<2>::from_data(TensorData::new(yva, [nva, 1]), &device);

    let mut model = Mlp::new(&device);
    println!(
        "3. {ntr} training rows, {nva} validation rows, {} parameters",
        model.num_params()
    );
    // Burn's AdamW defaults differ from PyTorch's (epsilon 1e-5, weight decay 1e-4); match them.
    let mut opt = AdamWConfig::new()
        .with_epsilon(1e-8)
        .with_weight_decay(0.01)
        .init();
    let mut rng = SplitMix64::new(0);
    let mut order: Vec<i64> = (0..ntr as i64).collect();
    let mut train_ms = 0.0; // training only; the RMSE checks are not timed
    for epoch in 1..=20 {
        rng.shuffle(&mut order);
        let (ms, ()) = timed_ms(|| {
            for batch in order.chunks(256) {
                let idx = Tensor::<1, Int>::from_data(
                    TensorData::new(batch.to_vec(), [batch.len()]),
                    &device,
                );
                let pred = model.forward(xtr.clone().select(0, idx.clone()));
                let loss = (pred - ytr.clone().select(0, idx)).powi_scalar(2).mean();
                let grads = GradientsParams::from_grads(loss.backward(), &model);
                model = opt.step(3e-3, model.clone(), grads);
            }
        });
        train_ms += ms;
        if [1, 5, 10, 20].contains(&epoch) {
            println!(
                "   epoch {epoch:>2}: train RMSE {:.3}, validation RMSE {:.3} euros",
                rmse(&model, &xtr, &ytr),
                rmse(&model, &xva, &yva)
            );
        }
    }
    println!("   training for 20 epochs took {:.2} s", train_ms / 1e3);
    Ok(())
}
```

Output of `RUST_BACKTRACE=0 cargo run --release --bin burn` (run 4 of 4; the panic message goes to the error stream):

```text
1. a: shape [2, 3]
Tensor {
  data:
[[14.0, 32.0],
 [32.0, 77.0]],
  shape:  [2, 2],
  device:  Device<Autodiff { device: Flex(Cpu), checkpointing: Disabled }>,
  kind:  "Float",
  dtype:  "f32",
}

thread 'main' (4508) panicked at /root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/burn-tensor-0.22.1/src/tensor/api/numeric.rs:842:9:
=== Tensor Operation Error ===
  Operation: 'Matmul'
  Reason:
    1. The inner dimension of matmul should be the same, but got 3 and 2. Lhs shape Shape { dims: [2, 3] }, rhs shape Shape { dims: [2, 3] }. 

note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
   a @ a with shapes [2, 3] and [2, 3] panicked: true
2. gradient of sum(w^2) at w = [1, -2, 3]: Tensor {
  data:
[2.0, -4.0, 6.0],
  shape:  [3],
  device:  Device<Flex(Cpu)>,
  kind:  "Float",
  dtype:  "f32",
}
3. 50000 training rows, 10000 validation rows, 1377 parameters
   epoch  1: train RMSE 0.598, validation RMSE 0.599 euros
   epoch  5: train RMSE 0.508, validation RMSE 0.514 euros
   epoch 10: train RMSE 0.506, validation RMSE 0.514 euros
   epoch 20: train RMSE 0.502, validation RMSE 0.510 euros
   training for 20 epochs took 0.53 s
```

**Reading it.** The same model, the same data and the same optimizer settings reached a validation RMSE of 0.510 euros, between Candle's 0.511 and PyTorch's 0.508, and four runs gave identical numbers: unlike Candle, Burn's CPU backend honours `device.seed(0)`. Its first epoch ended higher (0.599 against Candle's 0.565) because it started from Burn's own random weights, not PyTorch's. Training took 0.53 to 0.58 s over four runs, the fastest of the three frameworks on this small network: 1.4 to 1.5 times faster than Candle on one thread and three to three and a half times faster than PyTorch.

Two things in the listing are worth a second look. Burn's AdamW defaults are not PyTorch's: epsilon 1e-5 instead of 1e-8 and weight decay 1e-4 instead of 1e-2, read from the crate's source. A model ported between frameworks with defaults left alone is trained with a different optimizer, so the program sets both. And the printed tensors show where gradients live: `a`, made on the autodiff device, reports `Autodiff { device: Flex(Cpu) }`, while the gradient of `w` is a plain `Flex(Cpu)` tensor, outside the recorded graph.

Between the two frameworks, Candle is the smaller and simpler, close to PyTorch in feel, and strongest for running models others trained, which its error handling and safetensors loading suit. Burn is the more ambitious: a type system that knows tensor ranks, one model code for many hardware backends including the browser, and its own training infrastructure. Both are pre-1.0, and Burn's API changed substantially in the release used here.

## [L4] Tokenizers

A language model reads text as a sequence of integer *tokens*, and a tokenizer turns text into those integers and back. *Byte-pair encoding* (BPE), used by the GPT family and many others, starts from single bytes and learns a vocabulary by repeatedly merging the most frequent adjacent pair into a new token, until the vocabulary reaches the size asked for. The *byte-level* variant first maps every byte to a printable character (a space becomes `Ġ`), so any text, in any language or encoding, can be tokenized without an unknown-token fallback. The parts of this guide on language models treat tokenization properly; here it is the clearest example of a Rust library that Python users already run. Hugging Face's `tokenizers` Python package is the Rust crate with Python bindings, so training in Python and training in Rust run the same code.

Both programs train a byte-level BPE tokenizer with a vocabulary of 8,000 on the 152 top-level modules of Python 3.15's standard library, 4.9 MB of code, then tokenize one line and the whole corpus. The Python script, which runs first, saves the list of files and its trained tokenizer; the Rust program reads the same list and compares its tokenizer with the saved one. The Rust side, `src/bin/tokenize.rs`:

```rust
//! Chapter 2.9, layer 6: train and use a byte-level BPE tokenizer with the tokenizers crate,
//! the Rust library underneath Hugging Face's Python `tokenizers` package.

use ch2_9::timed_ms;
use tokenizers::decoders::DecoderWrapper;
use tokenizers::models::bpe::{BPE, BpeTrainerBuilder};
use tokenizers::normalizers::NormalizerWrapper;
use tokenizers::pre_tokenizers::byte_level::ByteLevel;
use tokenizers::processors::PostProcessorWrapper;
use tokenizers::{AddedToken, Tokenizer, TokenizerBuilder, TokenizerImpl};

type Bpe = TokenizerImpl<BPE, NormalizerWrapper, ByteLevel, PostProcessorWrapper, DecoderWrapper>;

fn main() -> tokenizers::Result<()> {
    let list = std::fs::read_to_string("../../python/data/corpus_files.txt")?;
    let files: Vec<String> = list.split_whitespace().map(String::from).collect();
    let texts: Vec<String> = files
        .iter()
        .map(std::fs::read_to_string)
        .collect::<Result<_, _>>()?;
    let mb = texts.iter().map(|t| t.len()).sum::<usize>() as f64 / 1e6;

    let mut trainer = BpeTrainerBuilder::new()
        .vocab_size(8000)
        .min_frequency(2)
        .show_progress(false)
        .special_tokens(vec![AddedToken::from("<|end|>", true)])
        .initial_alphabet(ByteLevel::alphabet().into_iter().collect())
        .build();
    let mut tok: Bpe = TokenizerBuilder::new()
        .with_model(BPE::default())
        .with_normalizer(None)
        .with_pre_tokenizer(Some(ByteLevel::default()))
        .with_post_processor(None)
        .with_decoder(Some(ByteLevel::default().into()))
        .build()?;
    let (ms, trained) = timed_ms(|| {
        tok.train_from_files(&mut trainer, files.clone())
            .map(|_| ())
    });
    trained?;
    println!(
        "1. trained on {} files ({mb:.1} MB) in {:.2} s, vocabulary {}",
        files.len(),
        ms / 1e3,
        tok.get_vocab_size(true)
    );

    let line = "def fare(distance_km: float) -> float:";
    let enc = tok.encode(line, true)?;
    println!(
        "2. {line:?} -> {} tokens: {:?}",
        enc.get_ids().len(),
        enc.get_tokens()
    );
    println!(
        "   ids {:?}, decoded back: {:?}",
        enc.get_ids(),
        tok.decode(enc.get_ids(), true)?
    );

    let inputs: Vec<&str> = texts.iter().map(String::as_str).collect();
    let mut best = f64::INFINITY;
    let mut n_tokens = 0;
    for _ in 0..3 {
        let (ms, encs) = timed_ms(|| tok.encode_batch(inputs.clone(), true));
        n_tokens = encs?.iter().map(|e| e.get_ids().len()).sum::<usize>();
        best = best.min(ms);
    }
    println!(
        "3. encode_batch: {n_tokens} tokens in {best:.0} ms, {:.1} MB/s, {:.2} bytes per token",
        mb / (best / 1e3),
        mb * 1e6 / n_tokens as f64
    );

    // The tokenizer the Python script trained on the same files, loaded from its JSON file.
    let py = Tokenizer::from_file("../../python/models/tokenizer_python.json")?;
    let same_vocab = py.get_vocab(true) == tok.get_vocab(true);
    let same_ids = py.encode(line, true)?.get_ids() == enc.get_ids();
    println!(
        "4. Python's tokenizer: same vocabulary {same_vocab}, same ids for the line {same_ids}"
    );
    Ok(())
}
```

The `Cargo.toml` entry turns off the crate's default features, a progress bar, the Oniguruma regular-expression engine and a C++ suffix-array library used to train other kinds of tokenizer, and turns the regular-expression engine back on, because the byte-level pre-tokenizer needs it: `tokenizers = { version = "0.23.2", default-features = false, features = ["onig"] }`. The Python side, `ch2_9_tokenizers.py`:

```python
"""Chapter 2.9, layer 6: train and use a BPE tokenizer from Python, with Hugging Face tokenizers.

The Python package is a thin layer over the Rust crate that src/bin/tokenize.rs uses directly.
"""

import sysconfig
import time
from pathlib import Path

from tokenizers import AddedToken, Tokenizer, decoders, models, pre_tokenizers, trainers

# The corpus: the top-level modules of this Python's standard library. The list is saved for the
# Rust program, src/bin/tokenize.rs, so both train on the same files.
files = [str(p) for p in sorted(Path(sysconfig.get_path("stdlib")).glob("*.py"))]
Path("data/corpus_files.txt").write_text("\n".join(files) + "\n")
texts = [Path(f).read_text(encoding="utf-8") for f in files]
mb = sum(len(t.encode()) for t in texts) / 1e6

tok = Tokenizer(models.BPE())
tok.pre_tokenizer = pre_tokenizers.ByteLevel()
tok.decoder = decoders.ByteLevel()
trainer = trainers.BpeTrainer(
    vocab_size=8000,
    min_frequency=2,
    show_progress=False,
    special_tokens=[AddedToken("<|end|>", special=True)],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
)
t = time.perf_counter()
tok.train(files, trainer)
print(
    f"1. trained on {len(files)} files ({mb:.1f} MB) in {time.perf_counter() - t:.2f} s, vocabulary {tok.get_vocab_size()}"
)
tok.save("models/tokenizer_python.json")

line = "def fare(distance_km: float) -> float:"
enc = tok.encode(line)
print(f"2. {line!r} -> {len(enc.ids)} tokens: {enc.tokens}")
print(f"   ids {enc.ids}, decoded back: {tok.decode(enc.ids)!r}")

best = float("inf")
for _ in range(3):
    t = time.perf_counter()
    encs = tok.encode_batch(texts)
    best = min(best, time.perf_counter() - t)
n_tokens = sum(len(e.ids) for e in encs)
print(
    f"3. encode_batch: {n_tokens:,} tokens in {best * 1e3:.0f} ms, {mb / best:.1f} MB/s, {mb * 1e6 / n_tokens:.2f} bytes per token"
)
```

Output of the Python script, with tokenizers 0.23.3 (run 4 of 4):

```text
1. trained on 152 files (4.9 MB) in 1.07 s, vocabulary 8000
2. 'def fare(distance_km: float) -> float:' -> 14 tokens: ['Ġdef', 'Ġfa', 're', '(', 'distance', '_', 'k', 'm', ':', 'Ġfloat', ')', 'Ġ->', 'Ġfloat', ':']
   ids [326, 1297, 264, 8, 6531, 63, 75, 77, 26, 1528, 9, 1189, 1528, 26], decoded back: ' def fare(distance_km: float) -> float:'
3. encode_batch: 1,371,700 tokens in 1144 ms, 4.3 MB/s, 3.57 bytes per token
```

Then of `cargo run --release --bin tokenize`, run afterwards so the Python tokenizer's file exists (run 4 of 4):

```text
1. trained on 152 files (4.9 MB) in 1.00 s, vocabulary 8000
2. "def fare(distance_km: float) -> float:" -> 14 tokens: ["Ġdef", "Ġfa", "re", "(", "distance", "_", "k", "m", ":", "Ġfloat", ")", "Ġ->", "Ġfloat", ":"]
   ids [326, 1297, 264, 8, 6531, 63, 75, 77, 26, 1528, 9, 1189, 1528, 26], decoded back: " def fare(distance_km: float) -> float:"
3. encode_batch: 1371700 tokens in 917 ms, 5.3 MB/s, 3.57 bytes per token
4. Python's tokenizer: same vocabulary true, same ids for the line true
```

**Reading it.** The two tokenizers are identical: the same 8,000-entry vocabulary and the same 14 ids for the test line. Timings on this shared machine varied from run to run, so the two programs were run in turn eight times (`tokenize_pairs.log`). Training took 0.95 to 1.21 s in Python and 0.91 to 1.14 s in Rust: the same work, done by the same code. Encoding the corpus took 973 to 1,383 ms from Python and 712 to 1,023 ms from Rust, and Rust was faster in all eight pairs, by 15 to 83 percent. With parallelism turned off (`TOKENIZERS_PARALLELISM=false`), Python still took 1,720 to 2,349 ms against Rust's 1,238 to 1,559, so the difference is not in how the work is shared between the two cores. The Python package is the same Rust code, compiled separately into a wheel and reached through a call that converts the 152 strings going in and wraps the results coming out; this chapter did not track the rest of the gap down. The lesson is the general one for a Rust library behind a Python interface: the work runs at Rust speed, and what is left to measure is the build and the crossing.

The tokens show what a vocabulary learned from Python code contains. `def`, `float` and `->`, each with its leading space (`Ġ`), are single tokens because they are frequent in the corpus, while `distance_km` took four tokens and `fare` two, and the decoded text gained a leading space from the byte-level pre-tokenizer's default of adding one at the start. On average a token covered 3.57 bytes of source code. A tokenizer trained on English prose would split this code differently, which is one reason code models train their own.

## [L5] Train in Python, serve in Rust

The most common way the two languages share a project is a split at the trained model: research and training stay in Python, where the libraries and the people are, and the finished model runs inside a Rust service, command-line tool or device, where a small, fast, self-contained program matters. What crosses the border is a file, in one of two kinds of format:

- **Weights only.** *safetensors* stores named tensors: a small JSON header giving each tensor's name, data type, shape and position, then the raw numbers. Loading it runs no code, unlike the pickle files chapter [2.6](06-pytorch.md) warned about, and the file can be memory-mapped, so nothing is copied until it is used. The receiving program must rebuild the network itself and look the tensors up by name.
- **The whole computation.** *ONNX* (Open Neural Network Exchange) stores the graph of operations together with the weights, so the receiving program needs no model code at all, only an engine that can run ONNX graphs.

`ch2_9_export.py` writes chapter [2.6](06-pytorch.md)'s trained fare network in both forms, after checking its predictions:

```python
# 2. The trained model of chapter 2.6, saved as safetensors and as ONNX.
def make_model() -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU(), nn.Linear(32, 1)
    )


model = make_model()
model.load_state_dict(torch.load("models/fare_mlp.pt"))
model.eval()
state = {k: v.contiguous() for k, v in model.state_dict().items()}
save_file(state, "models/fare_mlp.safetensors")
print(f"2. safetensors: {[(k, tuple(v.shape)) for k, v in state.items()]}")
X = torch.from_numpy(feats)
xva, yva = X[50_000:], torch.from_numpy(target[50_000:]).unsqueeze(1)
torch.onnx.export(
    model,
    (xva[:1],),
    "models/fare_mlp.onnx",
    input_names=["x"],
    output_names=["fare"],
    dynamic_shapes=({0: torch.export.Dim("batch")},),
    verbose=False,  # no progress messages
)
print("   ONNX: models/fare_mlp.onnx")
with torch.no_grad():
    pred = model(xva)
rmse = float(((pred - yva) ** 2).mean().sqrt())
print(f"3. validation RMSE {rmse:.4f}; first predictions {pred[:3, 0].tolist()}")

# 3. Inference speed: one ride at a time, and the 10,000 validation rides at once.
torch.set_num_threads(1)
with torch.no_grad():
    one = xva[:1]
    for _ in range(1000):
        model(one)
    t = time.perf_counter()
    for _ in range(20_000):
        model(one)
    single_us = (time.perf_counter() - t) / 20_000 * 1e6
    best = float("inf")
    for _ in range(20):
        t = time.perf_counter()
        model(xva)
        best = min(best, time.perf_counter() - t)
print(
    f"4. PyTorch, 1 thread: {single_us:.1f} us per single ride, {best * 1e3:.2f} ms for 10,000"
)
```

Its output (run 4 of 4, with PyTorch's export messages left out):

```text
2. safetensors: [('0.weight', (32, 8)), ('0.bias', (32,)), ('2.weight', (32, 32)), ('2.bias', (32,)), ('4.weight', (1, 32)), ('4.bias', (1,))]
   ONNX: models/fare_mlp.onnx
3. validation RMSE 0.5072; first predictions [6.631904125213623, 8.301820755004883, 7.661425590515137]
4. PyTorch, 1 thread: 16.1 us per single ride, 0.74 ms for 10,000
```

The `dynamic_shapes` argument marks the first dimension as a symbolic batch size, so the exported graph accepts any number of rides. The tensor names, `0.weight` to `4.bias`, are the positions of the layers in PyTorch's `nn.Sequential`, which is why the Candle model of the previous layers named its layers `0`, `2` and `4`. The Rust side, `src/bin/deploy.rs`, loads both files and runs the 10,000 validation rides through each:

```rust
//! Chapter 2.9, layer 7: train in Python, serve in Rust. The fare network trained by PyTorch in
//! chapter 2.6 runs here twice: its weights loaded into Candle from safetensors, and the whole
//! network loaded into tract from ONNX.

use candle_core::{DType, Device, Tensor};
use candle_nn::{Linear, Module, VarBuilder, linear};
use ch2_9::{FEATURES, load_features, timed_ms};
use std::hint::black_box;
use std::sync::Arc;
use tract_onnx::prelude::{Framework, InferenceModelExt, IntoRunnable, IntoTensor};
use tract_onnx::prelude::{TypedRunnableModel, tvec};

const SAFETENSORS: &str = "../../python/models/fare_mlp.safetensors";
const ONNX: &str = "../../python/models/fare_mlp.onnx";

struct Mlp {
    l1: Linear,
    l2: Linear,
    l3: Linear,
}

impl Module for Mlp {
    fn forward(&self, x: &Tensor) -> candle_core::Result<Tensor> {
        let h = self.l1.forward(x)?.relu()?;
        self.l3.forward(&self.l2.forward(&h)?.relu()?)
    }
}

type Tract = Arc<TypedRunnableModel>;

/// The ONNX network, optimized by tract. The batch size stays a symbol, `batch`, as PyTorch
/// exported it, and takes its value from each input.
fn tract_model() -> tract_onnx::prelude::TractResult<Tract> {
    tract_onnx::onnx()
        .model_for_path(ONNX)?
        .into_optimized()?
        .into_runnable()
}

fn run_tract(m: &Tract, x: &[f32], rows: usize) -> tract_onnx::prelude::TractResult<Vec<f32>> {
    let input = tract_onnx::prelude::tract_ndarray::Array2::from_shape_vec((rows, 8), x.to_vec())?;
    let out = m.run(tvec!(input.into_tensor().into()))?;
    Ok(out[0]
        .to_plain_array_view::<f32>()?
        .iter()
        .copied()
        .collect())
}

/// Mean microseconds per call over `reps` calls, after 100 warm-up calls.
fn per_call_us(reps: usize, mut f: impl FnMut()) -> f64 {
    for _ in 0..100 {
        f();
    }
    let (ms, ()) = timed_ms(|| (0..reps).for_each(|_| f()));
    ms * 1e3 / reps as f64
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let f = load_features(FEATURES)?;
    let (mut x, mut y) = (Vec::new(), Vec::new());
    for ((row, &fare), &train) in f.x.iter().zip(&f.fare).zip(&f.train) {
        if !train {
            x.extend_from_slice(row);
            y.push(fare);
        }
    }
    let n = y.len();
    let rmse = |p: &[f32]| {
        (p.iter()
            .zip(&y)
            .map(|(a, b)| ((a - b) as f64).powi(2))
            .sum::<f64>()
            / n as f64)
            .sqrt()
    };

    // 1. Candle: build the same layers, taking the weights from the safetensors file by name.
    let dev = Device::Cpu;
    // SAFETY: the file is memory-mapped; nothing else modifies it while this program runs.
    let vb = unsafe { VarBuilder::from_mmaped_safetensors(&[SAFETENSORS], DType::F32, &dev)? };
    let mlp = Mlp {
        l1: linear(8, 32, vb.pp("0"))?,
        l2: linear(32, 32, vb.pp("2"))?,
        l3: linear(32, 1, vb.pp("4"))?,
    };
    let xt = Tensor::from_vec(x.clone(), (n, 8), &dev)?;
    let candle_pred: Vec<f32> = mlp.forward(&xt)?.flatten_all()?.to_vec1()?;
    println!(
        "1. Candle: first predictions {:?}, validation RMSE {:.4}",
        &candle_pred[..3],
        rmse(&candle_pred)
    );

    // 2. tract: load and optimize the ONNX graph, then run it.
    let (load_ms, tract) = timed_ms(tract_model);
    let tract = tract?;
    let tract_pred = run_tract(&tract, &x, n)?;
    let gap = candle_pred
        .iter()
        .zip(&tract_pred)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0f32, f32::max);
    println!(
        "2. tract: loaded and optimized in {load_ms:.0} ms, first predictions {:?}, RMSE {:.4}, largest gap to Candle {gap:.1e}",
        &tract_pred[..3],
        rmse(&tract_pred)
    );

    // 3. Speed: one ride at a time, and all validation rides at once.
    let x1 = Tensor::from_vec(x[..8].to_vec(), (1, 8), &dev)?;
    let c1 = per_call_us(20_000, || {
        black_box(mlp.forward(&x1).unwrap());
    });
    let t1 = per_call_us(20_000, || {
        black_box(run_tract(&tract, &x[..8], 1).unwrap());
    });
    let cb = per_call_us(20, || {
        black_box(mlp.forward(&xt).unwrap());
    });
    let tb = per_call_us(20, || {
        black_box(run_tract(&tract, &x, n).unwrap());
    });
    println!(
        "3. one ride: Candle {c1:.1} us, tract {t1:.1} us; {n} rides: Candle {:.2} ms, tract {:.2} ms",
        cb / 1e3,
        tb / 1e3
    );
    Ok(())
}
```

Output of `cargo run --release --bin deploy`, then with `RAYON_NUM_THREADS=1` (one of four runs each):

```text
1. Candle: first predictions [6.6319036, 8.301821, 7.661426], validation RMSE 0.5072
2. tract: loaded and optimized in 2 ms, first predictions [6.6319036, 8.30182, 7.6614256], RMSE 0.5072, largest gap to Candle 3.8e-6
3. one ride: Candle 46.9 us, tract 7.3 us; 10000 rides: Candle 1.09 ms, tract 2.11 ms
1. Candle: first predictions [6.6319036, 8.301821, 7.661426], validation RMSE 0.5072
2. tract: loaded and optimized in 2 ms, first predictions [6.6319036, 8.30182, 7.6614256], RMSE 0.5072, largest gap to Candle 3.8e-6
3. one ride: Candle 2.4 us, tract 6.7 us; 10000 rides: Candle 0.77 ms, tract 1.90 ms
```

**Reading it.** Both routes reproduced PyTorch to within the last bit. PyTorch's first prediction, 6.631904125, is a float32 that Rust would print as 6.631904; Candle's 6.6319036 is the neighbouring float32, one step of about half a millionth below it. Of the three printed predictions, Candle matched PyTorch's in one and was one step away in two, tract matched in one and was one step away in two, and the validation RMSE was the same 0.5072 for all three. The largest gap between tract and Candle over all 10,000 rides was 3.8 millionths of a euro. One-step differences like these are what the same float32 arithmetic done in a different order produces, as chapter [2.8](08-numerical-rust.md) showed for sums. tract loaded and optimized the ONNX graph in 2 ms in seven of the eight runs and in 126 ms in one. Over four runs each:

| Engine | One ride | 10,000 rides |
| --- | --- | --- |
| PyTorch 2.15, one thread (Python) | 14.7–19.9 µs | 0.72–0.74 ms |
| Candle 0.11.1, two threads (default) | 46.3–48.0 µs | 0.78–1.23 ms |
| Candle 0.11.1, one thread | 2.3–2.4 µs | 0.77–0.92 ms |
| tract 0.23.11 | 6.7–7.9 µs | 1.89–2.40 ms |

(PyTorch's batch figure is the best of 20 calls, the Rust ones the mean of 20, which slightly favours PyTorch.) For one prediction at a time, the usual case in a web service, Candle on one thread was six to nine times faster than PyTorch, because there is no Python interpreter and no dispatcher between the request and three small matrix products. With its default two threads, Candle was the slowest of all, twenty times slower than on one: handing a tiny job to a second thread costs far more than the job. Any Rust inference service should measure with the thread count it will run, and set `RAYON_NUM_THREADS` deliberately. For the batch of 10,000, where arithmetic dominates, PyTorch's tuned kernels won, narrowly: Candle on one thread took 4 to 28 percent longer, and tract, which Sonos built to run small models on devices, took 2.6 to 3.3 times as long.

The deployment itself is where the difference is largest. The `deploy` binary, which contains Candle, tract and the program, is 36.0 MB, or 26.0 MB with symbols stripped, and depends only on the C library (`ldd` lists `libc`, `libm` and `libgcc_s`). Copying that one file is the whole installation. In this environment PyTorch's CPU-only build takes 767 MB on disk, before the Python interpreter itself; the default Linux build, measured when this chapter was first written, took 1.2 GB plus 3.0 GB of NVIDIA libraries installed alongside. Which route to choose depends on the model: safetensors into Candle (or Burn) for architectures you are willing to write in Rust, typically well-known ones that the frameworks already provide; ONNX into tract, or into ONNX Runtime through `ort`, when the model code should stay in Python and only the graph should travel.

## [L5] Choosing

The chapter's measurements in one picture: for each task, how many times faster the Rust version ran than the Python one, or the other way round.

![Rust won on small networks; mature Python libraries won most of the rest. From the layers of this chapter: ranges over four runs (eight for the tokenizer), each library at its fastest thread setting](images/09-1-rust-won-on-small-networks-mature.png)

*From the layers of this chapter: ranges over four runs (eight for the tokenizer), each library at its fastest thread setting*

Rust won where the work is many small steps, training and running a network of a few thousand weights, because it has no interpreter and no dispatcher between the steps. Python won where its libraries have had years of tuning, scikit-learn on all four classical models and PyTorch on a large batch, and where the Python package was simply built better, as with Polars. Where both sides run the same Rust code, as with tokenizers, the results were close. The rest of the choice rests on costs no timing shows.

**Compile time.** A clean build of this chapter's package, the native one with Rust 1.100, compiled 476 crates and took 20 minutes on the test machine, 38 minutes of processor time on its two cores. The Python packages arrive as compiled wheels, so installing them compiles nothing. With Rust 1.97, when this chapter was first written, a change to one program rebuilt in 3.9 s after the first build, adding the jemalloc allocator took 55 s, and turning on Polars' `strings` feature recompiled 17 crates in 9 minutes 42 seconds. Each set of features and each set of compiler flags is a build of its own: the native build of the Polars layer needed its own target directory and its own 20 minutes. Settle the features early, share one target directory where projects use the same crates, and give continuous integration a compilation cache (sccache is a common one).

**Dependencies and size.** What each program depends on, and what it weighs as a release build:

| Program | Crates in its dependency tree | Binary | Stripped |
| --- | --- | --- | --- |
| `linfa` (five linfa crates and ndarray) | 71 | 1.4 MB | 1.0 MB |
| `tokenize` (tokenizers) | 84 | 6.3 MB | 4.7 MB |
| `candle` (candle-core and candle-nn) | 140 | 6.0 MB | 4.9 MB |
| `burn` | 164 | 13.6 MB | 9.0 MB |
| `deploy` (Candle and tract) | 196 | 36.0 MB | 26.0 MB |
| `polars` | 281 | 104.3 MB | 69.6 MB |

Every crate in a tree is code someone else wrote that the program runs, and `Cargo.lock` pins every one of them. The tree also holds 24 crates in two or three versions at once, ndarray 0.16 and 0.17 among them, from the split described in the map layer: cargo builds both, and their types do not mix; `cargo tree -d` lists such duplicates. Stripping symbols, with `strip = true` under `[profile.release]` or the `strip` command, took about a fifth to a third off each binary; link-time optimization, a single codegen unit and `panic = "abort"` take off more, at the price of longer builds.

**What an audit says.** `cargo audit` (chapter [0.9](../part-00-orientation/09-your-workstation.md)) compares every package in `Cargo.lock` with the public list of known problems. On December 23, 2026, it found nine problems in three packages of this chapter. Two of these packages are never built: zip 0.6.6 and zstd-safe 5.0.2 belong to the link between Burn and LibTorch, which is switched off here, and `cargo tree -i zip@0.6.6` answers “nothing to print”. The third, quick-xml 0.39.4, comes with Polars. It reads the answers of cloud storage, and a prepared answer could slow it down or fill the memory. This chapter reads only local files, so none of the nine concerns it. A finding is a reason to look, not to panic. But look again after every update, and whenever a program starts to do something new.

**Version churn.** Every library in this chapter is below 1.0. While it was being written, besides the ndarray split and Burn's new tensor type, Burn 0.23 and tokenizers 1.0 were already in pre-release on crates.io, and still were when it was refreshed for Rust 1.100 (0.23.0-pre.3 and 1.0.0-rc.6), and the tokenizers documentation warned that the Python bindings of its release candidates could not yet train a tokenizer. Candle's CPU device, as the Candle layer found, cannot be seeded. The defence is ordinary engineering: commit `Cargo.lock`, upgrade one library at a time on purpose, with tests like those of chapter [2.7](07-rust-from-zero.md), and keep each library's types behind functions of your own, so that a breaking release changes one module.

**Coverage.** linfa offers about a dozen families of models, among them linear and logistic regression, elastic net, support vector machines, decision trees, naive Bayes, k-means, Gaussian mixtures, DBSCAN, PCA and t-SNE. scikit-learn offers several times as many, and its tuning showed in all four races above. Candle and Burn can define and train any network, but the pretrained models, data tools and examples are still mostly on the Python side.

Putting it together:

| Situation | Choice |
| --- | --- |
| Exploring data, prototyping, research, training at scale | Python: PyTorch, scikit-learn, Polars |
| A classical model inside a Rust program | linfa, if it has the algorithm; check its answers against scikit-learn's |
| DataFrame queries inside a Rust program | The polars crate, built with jemalloc and for the target processor, and measured |
| Serving a trained network from a Rust program | safetensors into Candle when the architecture exists in Rust; ONNX into tract, or into ONNX Runtime through `ort`, when it does not |
| Tokenizing at scale | tokenizers, from either language |
| Training small models in a Rust service or on a device | Burn or Candle |
| One slow Python function | Rust called from Python, the subject of chapter [2.10](10-python-and-rust-together.md) |

The community verdict quoted in the map layer fits these measurements: Rust is ready for inference and infrastructure, and Python remains the place for research, classical machine learning and training at scale. Chapter [2.10](10-python-and-rust-together.md) takes the other road between the two languages, Rust compiled into a Python package.

## Summary

- **The map.** Polars, tokenizers and safetensors are Rust libraries that Python users already run. Almost every Rust ML crate is below 1.0, and their dependencies can split, as ndarray 0.16 and 0.17 did.
- **linfa** follows scikit-learn's design, fit and then predict, and gave the same answers on a million rides (R² 0.9491, accuracy 0.8187). scikit-learn was faster on all four models, seven to nine times on k-means and least on the decision tree, where the ranges overlapped.
- **Polars from Rust** is the same engine with a wordier interface and feature flags, and it answered chapter [2.4](04-tabular-data-tools.md)'s question to the last digit. The Python wheel, built with a nightly compiler, jemalloc and AVX2 and from newer code, ran the query 1.9 to 2.9 times faster than the best Rust build. Stating the date format mattered more than either: four to eight times.
- **Candle and Burn** trained chapter [2.6](06-pytorch.md)'s network to the same validation error as PyTorch, an RMSE of about 0.51 euros. On this small network Candle on one thread took 0.80 to 0.82 s and Burn 0.53 to 0.58 s, against 1.72 to 1.88 s for PyTorch. Small work wants one thread: Candle on two was slower than on one.
- **tokenizers** is the same code in both languages and trained the same tokenizer. Encoding from Rust was 15 to 83 percent faster in eight paired runs, a difference in the build and the crossing, not in the algorithm.
- **Train in Python, serve in Rust.** safetensors carries named weights into a model rebuilt in Rust (Candle); ONNX carries the whole graph into an engine (tract). Both matched PyTorch's predictions to the last bit or one step from it. One prediction took 2.3 to 2.4 µs in Candle on one thread against 14.7 to 19.9 µs in PyTorch, and the whole server is one 26.0 MB file.
- **The costs** are a 20-minute clean build of 476 crates, feature flags that trigger rebuilds, interfaces that change between 0.x releases, and far fewer models. Rust is ready for inference and infrastructure; Python remains the place for research, classical machine learning and training at scale.

## Cheat sheet

| Task | Rust |
| --- | --- |
| Fit and predict with linfa | `let m = LinearRegression::new().fit(&Dataset::new(x, y))?;` then `m.predict(&x_test)` |
| Accuracy of a classifier | `pred.confusion_matrix(&test)?.accuracy()` |
| Lazy query in Polars | `LazyCsvReader::new(PlRefPath::from(path)).finish()?.filter(e).group_by([col("city")]).agg([len()]).collect()?` |
| Compare and combine expressions | `col("km").gt(lit(5)).and(col("pay").eq(lit("card")))` |
| Count rows, count non-null values | `len()`, `col("rating").count()` |
| Parse dates with a stated format | `col("start").str().to_datetime(None, None, StrptimeOptions { format: Some(fmt.into()), ..Default::default() }, lit("raise"))` |
| Use jemalloc | `#[global_allocator] static GLOBAL: tikv_jemallocator::Jemalloc = tikv_jemallocator::Jemalloc;` |
| Gradient in Candle | `let w = Var::new(&[0.5f32], &dev)?;` … `let g = loss.backward()?; g.get(&w)` |
| safetensors weights into Candle layers | `unsafe { VarBuilder::from_mmaped_safetensors(&[path], DType::F32, &dev)? }`, then `linear(8, 32, vb.pp("0"))?` |
| A Burn device with gradients | `let device = Device::flex().autodiff(); device.seed(0);` |
| Train a byte-level BPE tokenizer | `BpeTrainerBuilder::new().vocab_size(8000).build()`, then `tok.train_from_files(&mut trainer, files)?` |
| Load and use a tokenizer.json | `Tokenizer::from_file(path)?.encode(text, false)?.get_ids()` |
| Exact round trip with byte-level BPE | `ByteLevel::default().add_prefix_space(false)` |
| Export from PyTorch | `save_file(model.state_dict(), path)`; `torch.onnx.export(model, (x,), path, dynamic_shapes=({0: Dim("batch")},))` |
| Run an ONNX model | `tract_onnx::onnx().model_for_path(path)?.into_optimized()?.into_runnable()?` |
| Small inference on one thread | `RAYON_NUM_THREADS=1` |
| Crates present in two versions | `cargo tree -d` |
| A smaller binary | `strip = true` under `[profile.release]` |

## Exercises

The answer sketches cite `src/bin/exercises.rs`, run with `RAYON_NUM_THREADS=1` so that Candle uses one thread; its saved output is `exercises.out`. Timings are ranges over four runs.

**L3.**

1. The decision tree of the linfa layer had a maximum depth of 8. Fit depths 2, 4, 8, 12, 16 and 24, and report the training accuracy, the test accuracy and the time to fit. Where does more depth stop paying?
2. With Polars from Rust, count the rides, the ratings and the mean rating per payment method. The rating column has empty fields: check the answer with a plain loop, and see what happens to the mean if empty fields are read as 0.

**L4.**

3. Check Candle's automatic differentiation. For a linear model on 1,000 rides, compute the gradient of the mean squared error with `backward()` and with the formula (2/n) Xᵀ(Xw + b − y), and compare.
4. Does decoding the encoding of a text give the text back, with the tokenizer of the tokenizers layer? Try a line of code, the line `Málaga → 12,50 €`, and a line that starts with spaces. Then turn off `add_prefix_space` and try again.

**L5.**

5. Time Candle on one thread for batches of 1, 8, 64, 512 and 4,096 rides. How does the time per ride change, and what does that mean for a service that answers one request at a time?
6. Read `fare_mlp.safetensors` without any ML library: parse the header, list the tensors, check that they cover the file, and run the network for the first validation ride with plain loops.

**Answer sketches.**

1. Test accuracy rose from 0.3793 at depth 2 to 0.4826 at depth 8, 0.5065 at 12, 0.5141 at 16 and 0.5173 at 24, against 0.3496 for always guessing the commonest city (line 1). Training accuracy stayed within 0.001 to 0.004 of test accuracy at every depth, widening slowly as the tree deepened: with 800,000 training rides and two features, the extra depth was not yet memorizing rides, but each level bought less. The time to fit grew far faster than the accuracy: 141 to 198 ms at depth 2, 1.8 to 2.7 s at depth 8, and 15 to 20 s at depth 24. Beyond depth 12, under a point of accuracy cost twice the time. Part III chooses such settings properly, with validation data.
2. `len()` counts rows and `col("rating").count()` counts values that are not null. Card: 799,854 rides, 679,829 ratings, mean 2.9972; cash: 200,146 rides, 169,963 ratings, mean 2.9983; the loop agrees (line 2). The CSV reader turned the empty fields into nulls, and `mean` skips them, as in Python Polars. Reading the empty fields as 0 gave 2.5475 and 2.5462: the 15 percent of rides without a rating became an error of 0.45 points in the mean.
3. Candle's gradient for b was −11.20569, the formula's to the printed digits, and the largest relative gap over all nine entries of the gradient was 3.4e-7 (line 3), the size of float32 rounding; the formula was computed in f64.
4. With the default `add_prefix_space(true)`, the first two lines came back with an extra space at the start; the third, which already starts with a space, came back exactly, because the pre-tokenizer adds a space only when the text does not start with one (line 4). With `add_prefix_space(false)`, all three came back exactly. The byte-level design means any text can be encoded: `Málaga → 12,50 €`, 21 bytes and 16 characters, became 16 tokens, many of them single bytes, such as `Ã` and `¡` for the two bytes of `á`, because a vocabulary learned from Python's standard library had rarely seen them. For a model, keep the setting the tokenizer was trained with: changing it changes the ids the model sees.
5. A call took 2.7 to 3.5 µs for one ride, 3.5 to 4.0 µs for 8, 6.7 to 8.3 µs for 64, 32 to 34 µs for 512 and 254 to 348 µs for 4,096 (line 5). Per ride that is 2.65 to 3.52 µs, 0.44 to 0.50, 0.105 to 0.130, 0.063 to 0.066 and 0.062 to 0.085 µs. Eight rides cost little more than one: a fixed cost of about 3 µs per call dominates small batches, and the arithmetic dominates from about 512 rides. A busy service can gather the requests that arrive within a short window into one batch, trading a little latency for much more throughput; at light load, one request at a time is already fast.
6. The file is 5,916 bytes: an 8-byte little-endian length, a 400-byte JSON header and 5,508 bytes of data (line 6). The header maps each tensor's name to its data type, its shape and its byte range in the data; the six tensors, laid out in the order of their sorted names, cover the data exactly, 1,377 float32 numbers, which is the network's parameter count (8 × 32 + 32 + 32 × 32 + 32 + 32 + 1). Reading each tensor as little-endian f32 and running the three layers with plain loops gave 6.6319036 for the first validation ride, Candle's value to the last bit, one float32 step below PyTorch's. Nothing in the file can run as code, which is the point of the format.

## Interview questions

**L3. Hugging Face's tokenizers and Polars are installed as Python libraries. In what sense are they Rust?** Both are compiled Rust crates with a thin Python layer, built with PyO3, which converts the arguments going in and wraps the results coming out. The algorithms run as compiled Rust, so the Python versions run at Rust speed apart from that crossing and their build settings, and the same crates can be used from Rust directly.

**L3. Why is loading a pickled checkpoint risky, and what does safetensors do instead?** Unpickling can run arbitrary code chosen by whoever wrote the file. A safetensors file is a JSON header followed by raw numbers, so loading it only reads data; it can also be memory-mapped, so tensors are not copied until they are used. The price is that the loading program must build the network itself.

**L4. A small network trains faster in a Rust framework than in PyTorch on a CPU. Is Rust faster for deep learning?** Not in general. With layers of 32 units, each operation is tiny, and the fixed cost of every step, Python, PyTorch's dispatcher and autograd bookkeeping, dominates the arithmetic. With large matrices both sides call optimized kernels, and PyTorch's are mature: on a batch of 10,000 rides it beat Candle by about 40 percent. On a GPU, the kernels decide.

**L4. Your Rust inference service is slower on a 64-core server than on your laptop. What do you check first?** The thread pools. rayon's global pool is sized to the machine, so each tiny request may be split across dozens of threads and pay for waking them, while the web server runs its own threads alongside. Measure latency at the thread count you deploy, set `RAYON_NUM_THREADS` deliberately, often to 1 for small models, and batch requests when throughput matters.

**L5. safetensors or ONNX to move a model from PyTorch to a Rust service?** safetensors carries only the weights: the Rust side must reimplement the architecture, which is practical for standard architectures that Candle or Burn already provide and gives full control. ONNX carries the computation as well, so the model code stays in Python and any architecture travels, at the cost of depending on an engine's operator coverage and on the exporter. Either way, check the Rust predictions against PyTorch's on real inputs before shipping.

**L5. What risks does a dependency on a 0.x crate carry, and how do you contain them?** Any minor release may break the interface, two versions of a crate can end up in one program with incompatible types, and a small project may stop being maintained. Commit `Cargo.lock`, upgrade one dependency at a time behind tests, wrap the crate's types in your own module so that a breaking change stays local, check `cargo tree -d` for duplicates, and prefer crates with active maintainers and a published policy for releases.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L3 | [linfa](https://rust-ml.github.io/linfa/) | The algorithms linfa provides, with examples, and its relation to scikit-learn. |
| L3 | [Polars Rust API documentation](https://docs.pola.rs/api/rust/dev/polars/) | Every feature flag, and the build settings the Polars developers recommend for speed. |
| L4 | [Candle](https://github.com/huggingface/candle) | Hugging Face's minimal framework, with many ready model implementations in its examples. |
| L4 | [The Burn Book](https://burn.dev/books/burn/) | Burn's guide, from tensors and modules to training, backends and saving models. |
| L4 | [Hugging Face tokenizers documentation](https://huggingface.co/docs/tokenizers/index) | The pipeline of normalizer, pre-tokenizer, model and decoder, with the training options. |
| L5 | [safetensors](https://github.com/huggingface/safetensors) | The file format in full, and why it was designed to be safe and fast to load. |
| L5 | [tract](https://github.com/sonos/tract) | Sonos's inference engine: supported formats, operators and platforms. |
| L5 | [Minimizing Rust binary size](https://github.com/johnthagen/min-sized-rust) | Every setting that shrinks a release binary, with what each costs. |
| L5 | [Are we learning yet?](https://www.arewelearningyet.com/) | The community index of Rust's ML crates, and its verdict on where Rust is ready. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.8 Numerical Rust](08-numerical-rust.md) · [2.10 Python and Rust together →](10-python-and-rust-together.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
