# 2.7 Rust from zero

[Contents](../README.md) · [Part II](README.md) · [← 2.6 PyTorch](06-pytorch.md) · [2.8 Numerical Rust →](08-numerical-rust.md) · [Code](code/)

Rust is the second language of this guide. It compiles to machine code as fast as C or C++, and its compiler proves, before the program runs, that memory is never used after it is freed and that threads never race on shared data. This chapter teaches the language from zero for readers who know Python. Every program was compiled and run, and every compiler error shown here is the compiler's real output.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | First program, ownership and borrowing, structs, enums and errors | Write, build and run Rust programs with cargo, read the borrow checker's errors, and parse real data with errors handled as values |
| L3 | Traits and generics, lifetimes, tests and tooling | Design with traits, choose between static and dynamic dispatch, write borrowing types, and test, document and lint a crate |
| L4 | Memory and concurrency, performance | Share data across threads safely, and know what makes Rust code fast or slow, measured |

**Prerequisites.** Chapter [2.2](02-python-for-ml.md) (Python), and the ride data of chapter [2.4](04-tabular-data-tools.md). No C or C++ is assumed. Chapter [2.3](03-numpy-and-vectorization.md) already showed a Rust program in passing; this chapter explains the language properly.

The environment: Rust 1.100.1, the newest stable release, with the 2024 edition, on the two-core test machine. The code is one cargo package, `rust/ch2_7`, with a small library (`src/lib.rs`) and one program per layer in `src/bin/`.

## [L2] Why Rust, and a first program

Python is slow in loops (chapter [2.3](03-numpy-and-vectorization.md)) and gets its speed from libraries written in C, C++ and, increasingly, Rust: Polars and the Hugging Face tokenizers are written in Rust. Rust gives three things together that other languages give only in pairs:

- **Speed.** It compiles ahead of time to machine code, with no garbage collector and no interpreter.
- **Memory safety.** The compiler rejects programs that could read freed memory, run past the end of an array without a check, or let two threads change the same data at once.
- **Explicit errors.** Failure is a value of type `Result` or `Option` that the type system makes you handle, rather than an exception that may be thrown anywhere.

The price is a stricter compiler, and the next layers are mostly about understanding its rules.

*Cargo* is Rust's build tool and package manager in one. `cargo new ch2_7` creates a package: `Cargo.toml` holds the name, the edition and the dependencies, and code goes in `src/`. `cargo run` compiles and runs a program, `cargo build --release` compiles with optimizations, and `cargo test` runs the tests. Each file in `src/bin/` is its own program, run with `cargo run --bin first`.

```rust
//! Chapter 2.7: a first Rust program: values, types, functions and control flow.

use ch2_7::stats::{mean, std_dev};

/// A function: parameter and return types are always written out.
fn fare(base: f64, per_km: f64, km: f64) -> f64 {
    base + per_km * km // the last expression, without a semicolon, is the return value
}

fn main() {
    // 1. Variables are immutable unless declared `mut`; types are inferred or written
    let city = "Madrid"; // &str, a borrowed string slice
    let km: f64 = 2.5;
    let mut rides = 0; // i32 unless told otherwise
    rides += 1;
    println!(
        "1. {city}: {rides} ride of {km} km costs {:.2} euros",
        fare(3.5, 1.4, km)
    );

    // 2. Shadowing: a new variable with the same name, possibly a new type
    let km = km.round() as i64;
    println!("2. km rounded and converted to an integer: {km}");

    // 3. Control flow: if is an expression; match must cover every case
    let size = if km < 3 { "short" } else { "long" };
    let label = match km {
        0 => "none",
        1..=2 => "one or two",
        _ => "more",
    };
    println!("3. a {size} ride: {label}");

    // 4. A vector, a loop, and an iterator doing the same sum
    let fares = vec![4.14, 4.65, 5.69, 5.19, 5.06];
    let mut total = 0.0;
    for f in &fares {
        total += f;
    }
    let total_iter: f64 = fares.iter().sum();
    println!("4. total {total:.2} (loop) = {total_iter:.2} (iterator)");

    // 5. Functions that can fail to have an answer return Option
    println!(
        "5. mean {:?}, std {:?}, mean of nothing {:?}",
        mean(&fares),
        std_dev(&fares).map(|s| (s * 1000.0).round() / 1000.0),
        mean(&[])
    );

    // 6. Integer overflow: say what you want explicitly
    let big: u8 = 250;
    println!(
        "6. 250u8 + 10: checked {:?}, wrapping {}, saturating {}",
        big.checked_add(10),
        big.wrapping_add(10),
        big.saturating_add(10)
    );
}
```

Output of `cargo run --bin first`:

```text
1. Madrid: 1 ride of 2.5 km costs 7.00 euros
2. km rounded and converted to an integer: 3
3. a long ride: more
4. total 24.73 (loop) = 24.73 (iterator)
5. mean Some(4.946), std Some(0.584), mean of nothing None
6. 250u8 + 10: checked None, wrapping 4, saturating 255
```

The last line raises a question: what does plain `n + 10` do when it overflows? A second, tiny program reads the number at run time, so the compiler cannot see the overflow coming.

```rust
//! Chapter 2.7: plain integer overflow behaves differently in debug and release builds.

fn main() {
    // Read the number at run time so the compiler cannot see the overflow coming
    let n: u8 = std::env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(250);
    let sum = n + 10;
    println!("{n} + 10 = {sum}");
}
```

Output of `cargo run --bin overflow` (a debug build), then `cargo run --release --bin overflow`:

```text
thread 'main' (4212) panicked at src/bin/overflow.rs:9:15:
attempt to add with overflow
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace

250 + 10 = 4
```

**Reading it.** Most of the program reads like Python with types. Variables cannot change unless declared `mut`, which makes every mutation visible in the code. `if` and `match` are expressions that produce values, and `match` must cover every possible value: delete the `_` arm and the program no longer compiles. The loop and the iterator gave the same total, and the later layers show that they also compile to code that runs at the same speed. `mean` returns an `Option<f64>`: `Some(4.946)` for the five fares and `None` for an empty slice. Where Python would return NaN or raise an exception, Rust makes "no answer" a value the caller must deal with.

Overflow is the one place where debug and release builds differ by design. A debug build checks every arithmetic operation and *panicked*: it stopped the program with a message naming the file, line and column (the number in parentheses is the thread's id and varies from run to run). The release build skips the checks for speed, and 250 + 10 in an 8-bit unsigned integer wrapped around to 4. Neither is undefined behaviour as in C; both are documented. When overflow is possible, say what you want: `checked_add` returns `None`, `wrapping_add` wraps, and `saturating_add` stops at 255.

## [L2] Ownership and borrowing

Every value in Rust has exactly one *owner*, the variable or structure that holds it, and the value is freed when its owner goes out of scope. That single rule replaces both manual `free` and a garbage collector. Three consequences follow:

- **Moves.** Assigning a value that owns heap memory, such as a `String` or a `Vec`, *moves* it: the new variable becomes the owner and the old one can no longer be used. Small values such as numbers are `Copy` and are simply copied. `clone()` makes an explicit deep copy.
- **Borrowing.** A function that only needs to look at a value takes a reference, `&T`, and the caller keeps ownership. A function that changes it takes `&mut T`.
- **The borrowing rule.** At any moment a value has either any number of shared references or exactly one mutable reference, never both, and no reference may outlive the value it points to.

The compiler's *borrow checker* enforces the rule at compile time, at no run-time cost.

```rust
//! Chapter 2.7: ownership, moves, clones and borrows.

fn total_len(names: &[String]) -> usize {
    names.iter().map(|n| n.len()).sum() // borrows: the caller keeps ownership
}

fn shout(name: &mut String) {
    name.push('!'); // a mutable borrow may change the value in place
}

fn consume(names: Vec<String>) -> usize {
    names.len() // takes ownership; the vector is freed when this function returns
}

fn main() {
    // 1. Assignment moves heap data: one owner at a time
    let a = String::from("Lisbon");
    let b = a; // `a` is moved into `b`; using `a` now is a compile error
    println!("1. b = {b}");

    // 2. Copy types (numbers, bool, char) are copied instead
    let x = 5;
    let y = x;
    println!("2. x = {x}, y = {y}");

    // 3. clone() makes an explicit deep copy
    let c = b.clone();
    println!(
        "3. b = {b}, c = {c}, different buffers: {}",
        b.as_ptr() != c.as_ptr()
    );

    // 4. Borrowing: shared references (&) for reading, one &mut for writing
    let mut cities = vec![String::from("Madrid"), String::from("Porto")];
    println!("4. total length {}", total_len(&cities));
    shout(&mut cities[0]);
    println!("   after shout: {cities:?}");

    // 5. Slices borrow part of a collection or string without copying
    let word = &cities[1][0..3];
    println!("5. first three letters of {}: {word}", cities[1]);

    // 6. Moving into a function ends our ownership
    let n = consume(cities);
    println!("6. consumed {n} names; `cities` can no longer be used");
}
```

Output:

```text
1. b = Lisbon
2. x = 5, y = 5
3. b = Lisbon, c = Lisbon, different buffers: true
4. total length 11
   after shout: ["Madrid!", "Porto"]
5. first three letters of Porto: Por
6. consumed 2 names; `cities` can no longer be used
```

The interesting part is what the compiler refuses. Three short files in `errors/` each break one rule, compiled with `rustc --edition 2024`. The first tries to use a moved value:

```rust
fn main() {
    let a = String::from("Lisbon");
    let b = a;
    println!("{a} {b}");
}
```

```text
error[E0382]: borrow of moved value: `a`
 --> e1_use_after_move.rs:4:16
  |
2 |     let a = String::from("Lisbon");
  |         - move occurs because `a` has type `String`, which does not implement the `Copy` trait
3 |     let b = a;
  |             - value moved here
4 |     println!("{a} {b}");
  |                ^ value borrowed here after move
  |
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let b = a.clone();
  |              ++++++++
```

The second takes two mutable references into one vector:

```rust
fn main() {
    let mut v = vec![1, 2, 3];
    let first = &mut v[0];
    let second = &mut v[1];
    *first += *second;
}
```

```text
error[E0499]: cannot borrow `v` as mutable more than once at a time
 --> e2_two_mutable_borrows.rs:4:23
  |
3 |     let first = &mut v[0];
  |                      - first mutable borrow occurs here
4 |     let second = &mut v[1];
  |                       ^ second mutable borrow occurs here
5 |     *first += *second;
  |     ----------------- first borrow later used here
  |
  = help: use `.split_at_mut(position)` to obtain two mutable non-overlapping sub-slices
```

The third keeps a reference into a vector while growing it:

```rust
fn main() {
    let mut v = vec![1, 2, 3];
    let first = &v[0];
    v.push(4);
    println!("{first}");
}
```

```text
error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
 --> e3_borrow_while_growing.rs:4:5
  |
3 |     let first = &v[0];
  |                  - immutable borrow occurs here
4 |     v.push(4);
  |     ^^^^^^^^^ mutable borrow occurs here
5 |     println!("{first}");
  |                ----- immutable borrow later used here
```

(Each message ends with "aborting due to 1 previous error" and a pointer to `rustc --explain`, left out here.)

**Reading it.** The program shows the rules working. After `let b = a`, only `b` owns the string; the integers were simply copied; and `clone()` produced a second buffer at a different address. `total_len` borrowed the vector and `shout` changed one element in place through a mutable reference. The slice `&cities[1][0..3]` pointed into the existing string without copying. `consume` took ownership, freed the vector when it returned, and from then on any use of `cities` would not compile.

The errors are the reason to learn the rules: each prevents a real bug class. E0382 is a use after free in C++ terms, since the string's buffer now belongs to `b`. E0499 stops two writers from changing the same memory, the root of data races. E0502 is the subtlest and most valuable. `v.push(4)` may need a bigger buffer, move the elements there, and free the old one, which would leave `first` pointing at freed memory. In C++ that compiles and fails at random; in Rust it does not compile. The messages are good teachers: each names the error, points at the three lines involved, and often suggests a fix, such as `clone()` or `split_at_mut`. When the borrow checker refuses code, it is usually right that the code shares or mutates something in a way that could break.

## [L2] Structs, enums and errors as values

Rust builds data types from two pieces. A `struct` groups named fields, like a Python dataclass. An `enum` is a value that is exactly one of several variants, each of which may carry its own data. Enums are where Rust is most unlike Python, and the standard library uses them for its two most important types:

- `Option<T>` is either `Some(value)` or `None`. It replaces `None` checks and sentinel values.
- `Result<T, E>` is either `Ok(value)` or `Err(error)`. It replaces exceptions.

`match` takes these values apart, and the compiler insists that every variant is handled. The `?` operator handles the common case in one character: if the value is an `Err`, return it from the current function; otherwise unwrap the `Ok`.

The library module `src/rides.rs` parses the rides of chapter [2.4](04-tabular-data-tools.md). Its tests, at the bottom of the same file, appear in the tooling layer.

```rust
//! Parsing the ride table of chapter 2.4 from CSV, with errors as values.

use std::collections::HashMap;
use std::fmt;
use std::fs;
use std::str::FromStr;

/// How a ride was paid.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Payment {
    Card,
    Cash,
}

/// One row of rides.csv.
#[derive(Debug, Clone, PartialEq)]
pub struct Ride {
    pub id: u64,
    pub city: String,
    pub distance_km: f64,
    pub fare_eur: f64,
    pub payment: Payment,
    pub rating: Option<u8>, // missing for about 15% of rides
}

/// Everything that can go wrong with one line.
#[derive(Debug, PartialEq)]
pub enum ParseError {
    WrongFieldCount(usize),
    BadNumber { field: &'static str, text: String },
    UnknownPayment(String),
}

impl fmt::Display for ParseError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ParseError::WrongFieldCount(n) => write!(f, "expected 8 fields, found {n}"),
            ParseError::BadNumber { field, text } => write!(f, "{field}: '{text}' is not a number"),
            ParseError::UnknownPayment(p) => write!(f, "unknown payment '{p}'"),
        }
    }
}

impl std::error::Error for ParseError {}

fn number<T: FromStr>(field: &'static str, text: &str) -> Result<T, ParseError> {
    text.parse().map_err(|_| ParseError::BadNumber {
        field,
        text: text.to_string(),
    })
}

impl FromStr for Ride {
    type Err = ParseError;

    fn from_str(line: &str) -> Result<Self, Self::Err> {
        let f: Vec<&str> = line.split(',').collect();
        if f.len() != 8 {
            return Err(ParseError::WrongFieldCount(f.len()));
        }
        let payment = match f[6] {
            "card" => Payment::Card,
            "cash" => Payment::Cash,
            other => return Err(ParseError::UnknownPayment(other.to_string())),
        };
        let rating = if f[7].is_empty() {
            None
        } else {
            Some(number("rating", f[7])?)
        };
        Ok(Ride {
            id: number("ride_id", f[0])?,
            city: f[1].to_string(),
            distance_km: number("distance_km", f[3])?,
            fare_eur: number("fare_eur", f[5])?,
            payment,
            rating,
        })
    }
}

/// Reads a whole file; returns the rides and the number of lines that failed to parse.
pub fn load(path: &str) -> Result<(Vec<Ride>, usize), std::io::Error> {
    let text = fs::read_to_string(path)?;
    let mut rides = Vec::new();
    let mut bad = 0;
    for line in text.lines().skip(1) {
        match line.parse::<Ride>() {
            Ok(r) => rides.push(r),
            Err(_) => bad += 1,
        }
    }
    Ok((rides, bad))
}

/// Mean fare per city, sorted by city name.
pub fn mean_fare_by_city(rides: &[Ride]) -> Vec<(String, f64, usize)> {
    let mut sums: HashMap<&str, (f64, usize)> = HashMap::new();
    for r in rides {
        let e = sums.entry(r.city.as_str()).or_insert((0.0, 0));
        e.0 += r.fare_eur;
        e.1 += 1;
    }
    let mut out: Vec<_> = sums
        .into_iter()
        .map(|(c, (s, n))| (c.to_string(), s / n as f64, n))
        .collect();
    out.sort_by(|a, b| a.0.cmp(&b.0));
    out
}
```

The program `src/bin/rides.rs` uses the module on the full million-ride file:

```rust
//! Chapter 2.7: load the million rides of chapter 2.4, with errors handled as values.

use ch2_7::rides::{ParseError, Ride, load, mean_fare_by_city};
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. Parse the whole CSV; `?` returns early if the file cannot be read
    let t0 = Instant::now();
    let (rides, bad) = load("../../python/data/rides.csv")?;
    let secs = t0.elapsed().as_secs_f64();
    println!(
        "1. parsed {} rides ({bad} bad lines) in {secs:.2} s",
        rides.len()
    );

    // 2. Aggregate with a HashMap
    let t0 = Instant::now();
    let by_city = mean_fare_by_city(&rides);
    let ms = t0.elapsed().as_secs_f64() * 1000.0;
    for (city, mean, n) in &by_city {
        println!("2. {city:<9} {n:>7} rides, mean fare {mean:.2}");
    }
    println!("   aggregation took {ms:.1} ms");

    // 3. Options: missing ratings are None, not a magic number
    let rated: Vec<u8> = rides.iter().filter_map(|r| r.rating).collect();
    let mean_rating = rated.iter().map(|&r| r as f64).sum::<f64>() / rated.len() as f64;
    println!(
        "3. {} rides rated, mean rating {mean_rating:.4}",
        rated.len()
    );

    // 4. A malformed line becomes an error value we can inspect
    let err = "7,Faro,2026-01-01 00:00:00,two,9.0,5.0,card,4".parse::<Ride>();
    if let Err(e @ ParseError::BadNumber { .. }) = &err {
        println!("4. rejected: {e}");
    }
    Ok(())
}
```

Output of `cargo run --release --bin rides` (run 4 of 4):

```text
1. parsed 1000000 rides (0 bad lines) in 0.27 s
2. Lisbon     299855 rides, mean fare 6.34
2. Madrid     349767 rides, mean fare 7.08
2. Porto      150235 rides, mean fare 5.93
2. Seville     99963 rides, mean fare 5.67
2. Valencia   100180 rides, mean fare 6.09
   aggregation took 35.1 ms
3. 849792 rides rated, mean rating 2.9974
4. rejected: distance_km: 'two' is not a number
```

For comparison, `ch2_7_rides_python.py` does the same work in plain Python with the `csv` module, storing each ride as a tuple:

```python
"""Chapter 2.7: the same parse-and-aggregate task as rides.rs, in plain Python."""

import csv
import time
from collections import defaultdict

t0 = time.perf_counter()
rides = []
with open("data/rides.csv", newline="") as f:
    reader = csv.reader(f)
    next(reader)  # header
    for row in reader:
        rating = int(row[7]) if row[7] else None
        rides.append(
            (int(row[0]), row[1], float(row[3]), float(row[5]), row[6], rating)
        )
parse_s = time.perf_counter() - t0

t0 = time.perf_counter()
sums: defaultdict[str, list[float]] = defaultdict(lambda: [0.0, 0])
for ride in rides:
    s = sums[ride[1]]  # the city
    s[0] += ride[3]  # the fare
    s[1] += 1
agg_ms = (time.perf_counter() - t0) * 1000
print(f"1. parsed {len(rides)} rides in {parse_s:.2f} s")
for city in sorted(sums):
    total, n = sums[city]
    print(f"2. {city:<9} {int(n):>7} rides, mean fare {total / n:.2f}")
print(f"   aggregation took {agg_ms:.1f} ms")
```

Output:

```text
1. parsed 1000000 rides in 1.07 s
2. Lisbon     299855 rides, mean fare 6.34
2. Madrid     349767 rides, mean fare 7.08
2. Porto      150235 rides, mean fare 5.93
2. Seville     99963 rides, mean fare 5.67
2. Valencia   100180 rides, mean fare 6.09
   aggregation took 126.4 ms
```

**Reading it.** Both programs agree with each other and with pandas in chapter [2.4](04-tabular-data-tools.md): the same five means, and 849,792 rated rides with a mean rating of 2.9974. The types carry the meaning. `rating` is an `Option<u8>`, so the 150,208 missing ratings are `None`, and `filter_map` keeps just the `Some` values without any NaN handling. `Payment` is an enum, so a typo such as "crad" cannot sneak through as a string; it becomes `ParseError::UnknownPayment`.

The error handling shows the Rust style. `ParseError` lists every way a line can fail, and each variant carries what a person needs to fix it, such as the field name and the text that would not parse. In `from_str`, each `?` either unwraps a parsed number or returns the error at once, so the happy path reads straight down. `main` returns a `Result` too, so a missing file ends the program with its error message instead of a crash. Nothing can throw from somewhere unexpected: every function that can fail says so in its signature.

Speed is a by-product here, not the point. The release build parsed the million lines in 0.26 to 0.29 seconds over four runs, against 0.99 to 1.30 seconds for Python's `csv` module, which is itself written in C. The aggregation took 29 to 35 ms in Rust and 118 to 141 ms in Python, where every addition goes through the interpreter. And Polars, in chapter [2.4](04-tabular-data-tools.md), read the same CSV in 68 to 93 ms, because it parses in parallel and avoids the work this simple version does: it splits each line into a temporary `Vec` and copies every city name into its own `String`. The lifetimes layer measures what that copying costs. Compiled code is a starting point for speed, not a guarantee of it.

## [L3] Traits and generics

A *trait* is a set of methods a type promises to provide, like an interface or a Python protocol. A trait can also supply default methods built on the required ones. Code that works with any type implementing a trait can be written in two ways:

- **Generics** (`fn total<M: Model>(m: &M)`). The compiler makes a separate, specialized copy of the function for each concrete type it is used with. This is called *monomorphization*, and it gives *static dispatch*: the method is known at compile time and can be inlined.
- **Trait objects** (`&dyn Model`, `Box<dyn Model>`). One copy of the function serves every type. Each call looks up the method in a table at run time, which is *dynamic dispatch*. It is the only way to keep different types in one collection.

Closures (`|x| x * 2`) are anonymous functions that can capture variables from their surroundings. Iterator adapters such as `map`, `filter` and `sum` take closures and are designed to compile to plain loops. The library's `src/model.rs` defines one trait with two implementations.

```rust
//! A tiny model interface, used to compare static and dynamic dispatch.

/// Anything that can predict a fare from a distance.
pub trait Model {
    fn predict(&self, km: f64) -> f64;

    /// Mean squared error on paired data; every model gets this for free.
    fn mse(&self, km: &[f64], fare: &[f64]) -> f64 {
        let n = km.len() as f64;
        km.iter()
            .zip(fare)
            .map(|(&x, &y)| (self.predict(x) - y).powi(2))
            .sum::<f64>()
            / n
    }
}

/// Predicts the same value for every ride.
pub struct Constant(pub f64);

/// fare = intercept + slope * km
pub struct Linear {
    pub intercept: f64,
    pub slope: f64,
}

impl Model for Constant {
    fn predict(&self, _km: f64) -> f64 {
        self.0
    }
}

impl Model for Linear {
    fn predict(&self, km: f64) -> f64 {
        self.intercept + self.slope * km
    }
}

impl Linear {
    /// Least-squares fit of a line, in closed form.
    pub fn fit(km: &[f64], fare: &[f64]) -> Linear {
        let n = km.len() as f64;
        let (mx, my) = (km.iter().sum::<f64>() / n, fare.iter().sum::<f64>() / n);
        let sxy: f64 = km.iter().zip(fare).map(|(x, y)| (x - mx) * (y - my)).sum();
        let sxx: f64 = km.iter().map(|x| (x - mx).powi(2)).sum();
        let slope = sxy / sxx;
        Linear {
            intercept: my - slope * mx,
            slope,
        }
    }
}
```

The program fits the models to the million rides and times the two kinds of dispatch:

```rust
//! Chapter 2.7: traits and generics, static and dynamic dispatch, iterators and closures.

use ch2_7::model::{Constant, Linear, Model};
use ch2_7::rides::load;
use std::hint::black_box;
use std::time::Instant;

/// Generic: compiled once per concrete model type (static dispatch).
fn total_static<M: Model>(m: &M, km: &[f64]) -> f64 {
    km.iter().map(|&x| m.predict(x)).sum()
}

/// Trait object: one compiled version, the method looked up at run time (dynamic dispatch).
fn total_dynamic(m: &dyn Model, km: &[f64]) -> f64 {
    km.iter().map(|&x| m.predict(x)).sum()
}

fn best_ms(mut f: impl FnMut() -> f64) -> f64 {
    (0..5)
        .map(|_| {
            let t0 = Instant::now();
            black_box(f());
            t0.elapsed().as_secs_f64() * 1000.0
        })
        .fold(f64::INFINITY, f64::min)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let (rides, _) = load("../../python/data/rides.csv")?;
    let km: Vec<f64> = rides.iter().map(|r| r.distance_km).collect();
    let fare: Vec<f64> = rides.iter().map(|r| r.fare_eur).collect();

    // 1. Two types implementing one trait
    let line = Linear::fit(&km, &fare);
    let mean = Constant(fare.iter().sum::<f64>() / fare.len() as f64);
    println!(
        "1. line: fare = {:.3} + {:.3} * km",
        line.intercept, line.slope
    );
    println!(
        "   MSE: constant {:.3}, line {:.3}",
        mean.mse(&km, &fare),
        line.mse(&km, &fare)
    );

    // 2. A collection of different models needs trait objects
    let models: Vec<(&str, Box<dyn Model>)> = vec![
        ("constant", Box::new(Constant(6.45))),
        ("line", Box::new(line)),
    ];
    for (name, m) in &models {
        println!(
            "2. {name:<8} predicts {:.2} euros for 10 km",
            m.predict(10.0)
        );
    }

    // 3. Static against dynamic dispatch, 1,000,000 predictions, best of 5
    let lin = Linear {
        intercept: 3.0,
        slope: 1.3,
    };
    let s = best_ms(|| total_static(&lin, black_box(&km)));
    let d = best_ms(|| total_dynamic(black_box(&lin as &dyn Model), black_box(&km)));
    println!("3. static {s:.2} ms, dynamic {d:.2} ms");

    // 4. A closure captures `limit`; an iterator chain against a hand-written loop
    let limit = 5.0;
    let chain: f64 = rides
        .iter()
        .filter(|r| r.distance_km > limit)
        .map(|r| r.fare_eur)
        .sum();
    let mut looped = 0.0;
    for r in &rides {
        if r.distance_km > limit {
            looped += r.fare_eur;
        }
    }
    let tc = best_ms(|| {
        black_box(&rides)
            .iter()
            .filter(|r| r.distance_km > limit)
            .map(|r| r.fare_eur)
            .sum()
    });
    let tl = best_ms(|| {
        let mut acc = 0.0;
        for r in black_box(&rides) {
            if r.distance_km > limit {
                acc += r.fare_eur;
            }
        }
        acc
    });
    println!(
        "4. fares over {limit} km: chain {chain:.2}, loop {looped:.2}; chain {tc:.2} ms, loop {tl:.2} ms"
    );
    Ok(())
}
```

Output of `cargo run --release --bin traits`:

```text
1. line: fare = 3.252 + 0.981 * km
   MSE: constant 4.977, line 0.547
2. constant predicts 6.45 euros for 10 km
2. line     predicts 13.07 euros for 10 km
3. static 0.56 ms, dynamic 2.14 ms
4. fares over 5 km: chain 1582039.13, loop 1582039.13; chain 2.09 ms, loop 2.52 ms
```

**Reading it.** Both models implement `Model`, and both got `mse` for free from the trait's default method. A single line through all cities explains most of the fare: its MSE of 0.547 against 4.977 for the constant. It cannot reach the 0.25 of the noise (0.5 euros squared), because each city has its own tariff, the missing variable the residual plots of chapter [2.5](05-visualization.md) showed. The vector `models` holds a `Constant` and a `Linear` side by side, which only trait objects allow.

`std::hint::black_box` hides a value from the optimizer so that a benchmark measures real work. Without it, the compiler can compute a result at compile time, or skip work whose result is never used. The first version of this program passed `&lin` straight to `total_dynamic`. The compiler could see the concrete type and *devirtualized* the call, and both versions took the same time, an easy way to fool yourself. With the type hidden, over four runs static dispatch took 0.53 to 0.71 ms for a million predictions and dynamic dispatch 2.14 to 2.55 ms, about four times slower. A dynamic call cannot be inlined, so the loop pays one indirect function call per element, while the generic version inlines `predict`, leaving a multiply and two additions per element. Prefer generics in hot loops; trait objects cost a little per call and are the right tool for collections of mixed types and for plugin-style code.

The iterator chain and the hand-written loop gave the same sum to the cent. The chain was no slower in three of four runs, 2.09 to 2.70 ms against 2.52 to 3.02 for the loop, and slower in the fourth, 3.54 against 2.62: the two compile to different code, and at this size the difference is mostly the machine's noise. Iterators are a zero-cost abstraction in the sense that matters: you pay nothing for writing clearer code. The closure captured `limit` from its surroundings by reference, with no allocation.

## [L3] Lifetimes

A *lifetime* is the stretch of the program during which a reference is valid. The compiler tracks lifetimes for every reference, and usually works them out itself. It needs help in one situation: when a function returns a reference and could have borrowed it from more than one input. The compiler then cannot tell how long the result may be used. A lifetime parameter, written `'a`, names the relationship: `fn longest<'a>(a: &'a str, b: &'a str) -> &'a str` says the result lives no longer than either input. Structs that hold references need the same annotation, and in exchange they can view data without copying it.

Two compiler errors show what lifetimes protect against. First, the signature that does not say where the result comes from:

```rust
fn longest(a: &str, b: &str) -> &str {
    if a.len() > b.len() { a } else { b }
}

fn main() {
    println!("{}", longest("Lisbon", "Porto"));
}
```

```text
error[E0106]: missing lifetime specifier
 --> e4_missing_lifetime.rs:1:33
  |
1 | fn longest(a: &str, b: &str) -> &str {
  |               ----     ----     ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but the signature does not say whether it is borrowed from `a` or `b`
help: consider introducing a named lifetime parameter
  |
1 | fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
  |           ++++     ++          ++          ++
```

Second, a reference that outlives its value:

```rust
fn main() {
    let r;
    {
        let s = String::from("Faro");
        r = &s;
    }
    println!("{r}");
}
```

```text
error[E0597]: `s` does not live long enough
 --> e6_dangling.rs:5:13
  |
4 |         let s = String::from("Faro");
  |             - binding `s` declared here
5 |         r = &s;
  |             ^^ borrowed value does not live long enough
6 |     }
  |     - `s` dropped here while still borrowed
7 |     println!("{r}");
  |                - borrow later used here
```

The program puts lifetimes to work: a borrowing struct, and a measurement of what copying strings costs.

```rust
//! Chapter 2.7: lifetimes, and zero-copy parsing with borrowed string slices.

use std::fs;
use std::hint::black_box;
use std::time::Instant;

/// The returned slice borrows from one of the inputs, so it lives as long as both do.
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

/// A view of one CSV line: it holds slices of the line, never copies.
struct Fields<'a> {
    city: &'a str,
    fare: &'a str,
}

impl<'a> Fields<'a> {
    fn parse(line: &'a str) -> Option<Fields<'a>> {
        let mut it = line.split(',');
        let city = it.nth(1)?;
        let fare = it.nth(3)?; // skips start, distance and duration
        Some(Fields { city, fare })
    }
}

fn best_ms(mut f: impl FnMut() -> usize) -> (f64, usize) {
    let mut out = 0;
    let best = (0..3)
        .map(|_| {
            let t0 = Instant::now();
            out = black_box(f());
            t0.elapsed().as_secs_f64() * 1000.0
        })
        .fold(f64::INFINITY, f64::min);
    (best, out)
}

fn main() -> std::io::Result<()> {
    // 1. A function whose result borrows from its arguments
    let a = String::from("Valencia");
    let winner = longest(&a, "Faro");
    println!("1. longest name: {winner}");

    // 2. A struct that borrows: it cannot outlive the line it points into
    let text = fs::read_to_string("../../python/data/rides.csv")?;
    let first = text.lines().nth(1).unwrap_or_default();
    if let Some(f) = Fields::parse(first) {
        println!(
            "2. first ride: city {}, fare {} (both slices of the line)",
            f.city, f.fare
        );
    }

    // 3. The cost of copying: three ways to split a million lines
    let lines: Vec<&str> = text.lines().skip(1).collect();
    let (owned, n1) = best_ms(|| {
        lines
            .iter()
            .map(|l| {
                l.split(',')
                    .map(String::from)
                    .collect::<Vec<String>>()
                    .len()
            })
            .sum()
    });
    let (borrowed, n2) = best_ms(|| {
        lines
            .iter()
            .map(|l| l.split(',').collect::<Vec<&str>>().len())
            .sum()
    });
    let (lazy, n3) = best_ms(|| lines.iter().map(|l| l.split(',').count()).sum());
    println!("3. fields counted: {n1}, {n2}, {n3}");
    println!("   Vec<String> {owned:.0} ms | Vec<&str> {borrowed:.0} ms | no Vec {lazy:.0} ms");
    Ok(())
}
```

Output of `cargo run --release --bin lifetimes`:

```text
1. longest name: Valencia
2. first ride: city Madrid, fare 4.14 (both slices of the line)
3. fields counted: 8000000, 8000000, 8000000
   Vec<String> 221 ms | Vec<&str> 85 ms | no Vec 51 ms
```

**Reading it.** E0106 is the compiler asking a question it cannot answer alone, and the help text gives the answer: one lifetime `'a` shared by both inputs and the result. E0597 is the bug that lifetimes exist to stop. `s` is freed at the closing brace while `r` still points at it; in C this compiles and reads freed memory. With the annotation, `longest` returned "Valencia" as a slice of the caller's own string, without copying it.

`Fields<'a>` holds two slices into a line of the CSV text, so it can never outlive that text; the compiler would reject any attempt. This is *zero-copy parsing*. The measurement shows why it matters. Splitting all 1,000,000 lines into 8,000,000 fields took 221 to 233 ms over four runs when each field was copied into its own `String`, 80 to 89 ms when the fields were `&str` slices collected into a `Vec`, and 50 to 55 ms when they were counted straight from the iterator without any `Vec`. Every `String` is a heap allocation, and 8 million of them more than doubled the time. The ride parser of the previous layer still copies each city name and builds a `Vec` per line; rewriting it with borrowed fields is exercise 6. Fast parsers such as Polars are built on this principle: borrow, do not copy.

## [L3] Tests, documentation and tooling

Rust's tools come with the compiler and every project uses the same ones:

- **`cargo test`** runs three kinds of tests: *unit tests*, functions marked `#[test]` inside a `#[cfg(test)]` module next to the code they test; *integration tests* in a `tests/` folder; and *doc tests*, the code examples in documentation comments, compiled and run so that the documentation cannot go stale.
- **`cargo doc`** builds HTML documentation from the `///` comments.
- **`cargo fmt`** formats the code in the one standard style.
- **`cargo clippy`** runs several hundred lints that catch common mistakes and unidiomatic code.

The statistics module carries both unit tests and doc tests:

````rust
//! Summary statistics over slices of numbers.

/// Mean of the values, or `None` when there are none.
///
/// ```
/// use ch2_7::stats::mean;
/// assert_eq!(mean(&[1.0, 2.0, 3.0]), Some(2.0));
/// assert_eq!(mean(&[]), None);
/// ```
pub fn mean(xs: &[f64]) -> Option<f64> {
    if xs.is_empty() {
        return None;
    }
    Some(xs.iter().sum::<f64>() / xs.len() as f64)
}

/// Sample standard deviation (dividing by n - 1), or `None` for fewer than two values.
///
/// ```
/// use ch2_7::stats::std_dev;
/// let s = std_dev(&[2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]).unwrap();
/// assert!((s - 2.138).abs() < 1e-3);
/// ```
pub fn std_dev(xs: &[f64]) -> Option<f64> {
    if xs.len() < 2 {
        return None;
    }
    let m = mean(xs)?;
    let ss: f64 = xs.iter().map(|x| (x - m).powi(2)).sum();
    Some((ss / (xs.len() - 1) as f64).sqrt())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mean_of_one_value_is_that_value() {
        assert_eq!(mean(&[4.5]), Some(4.5));
    }

    #[test]
    fn std_dev_needs_two_values() {
        assert_eq!(std_dev(&[1.0]), None);
        assert_eq!(std_dev(&[1.0, 1.0]), Some(0.0));
    }
}
````

The tests at the bottom of `src/rides.rs` check the parser on good lines, a missing rating, and three kinds of bad line:

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_a_good_line() {
        let r: Ride = "0,Madrid,2026-02-20 08:28:52,1.17,8.2,4.14,card,4"
            .parse()
            .unwrap();
        assert_eq!(r.city, "Madrid");
        assert_eq!(r.rating, Some(4));
        assert_eq!(r.payment, Payment::Card);
    }

    #[test]
    fn missing_rating_is_none() {
        let r: Ride = "1,Porto,2026-01-02 10:00:00,2.0,9.0,5.0,cash,"
            .parse()
            .unwrap();
        assert_eq!(r.rating, None);
    }

    #[test]
    fn reports_what_went_wrong() {
        let e = "2,Porto,x,abc,9.0,5.0,cash,3".parse::<Ride>().unwrap_err();
        assert_eq!(e.to_string(), "distance_km: 'abc' is not a number");
        let e = "3,Porto,x,1.0,9.0,5.0,bitcoin,3"
            .parse::<Ride>()
            .unwrap_err();
        assert_eq!(e, ParseError::UnknownPayment("bitcoin".into()));
        assert_eq!(
            "a,b".parse::<Ride>().unwrap_err(),
            ParseError::WrongFieldCount(2)
        );
    }
}
```

Output of `cargo test --lib` and `cargo test --doc` (compile lines removed):

```text
     Running unittests src/lib.rs (target/debug/build/ch2_7/97c1b5c9c33a3623/out/ch2_7-97c1b5c9c33a3623)
running 5 tests
test rides::tests::missing_rating_is_none ... ok
test rides::tests::parses_a_good_line ... ok
test rides::tests::reports_what_went_wrong ... ok
test stats::tests::mean_of_one_value_is_that_value ... ok
test stats::tests::std_dev_needs_two_values ... ok
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
   Doc-tests ch2_7
running 2 tests
test src/stats.rs - stats::mean (line 5) ... ok
test src/stats.rs - stats::std_dev (line 19) ... ok
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
all doctests ran in 0.32s; merged doctests compilation took 0.31s
```

Clippy, run on the first draft of the performance program in the next layer, objected to an index loop:

```text
warning: the loop variable `i` is only used to index `xs`
  --> src/bin/perf.rs:10:14
   |
10 |     for i in 0..xs.len() {
   |              ^^^^^^^^^^^
   |
note: for this index operation
  --> src/bin/perf.rs:11:22
   |
11 |         s += xs[i] * xs[i]; // checked: panics if i were out of range
   |                      ^^^^^
   = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#needless_range_loop
   = note: `#[warn(clippy::needless_range_loop)]` on by default
help: consider using an iterator
   |
10 -     for i in 0..xs.len() {
10 +     for <item> in &xs {
```

**Reading it.** Five unit tests and two doc tests passed. The doc tests are the examples in the `///` comments: `cargo test` compiled each into a small program that uses the crate as an outside user would, and ran it. An example that stops matching the code fails the test suite, so Rust documentation rarely lies. The parser tests check behaviour, not just success: the exact error message for a bad number, the exact variant for an unknown payment, and the field count for a short line. Because `ParseError` derives `PartialEq`, errors can be compared directly with `assert_eq!`.

Clippy's warning is typical of how it teaches: it names the problem, links to the explanation and shows the idiomatic rewrite. Here the index loop is deliberate, since the next layer compares it with an iterator, so the code silences this one lint on purpose with `#[allow(clippy::needless_range_loop)]` and a comment saying why. That is the right way to disagree with a lint: locally and with a reason, never by turning lints off for the whole project. In a team, `cargo fmt --check` and `cargo clippy -- -D warnings` (which turns every warning into an error) are the usual first two steps of continuous integration (chapter [2.11](11-software-engineering-for-ml.md)).

## [L4] Memory and concurrency

Rust gives you control over where data lives, in the same way as C. Local variables of fixed size live on the *stack*, which is fast and freed automatically when the function returns. Anything whose size is known only at run time, or that must outlive the function, lives on the *heap*, owned by a value on the stack that points to it: a `Vec`, a `String`, a `Box`. Ownership still works when one owner is not enough, through a few standard *smart pointers*:

- `Rc<T>` counts references, so several owners can share one value in one thread.
- `RefCell<T>` moves the borrowing rule from compile time to run time, allowing mutation through a shared handle.
- `Arc<T>` and `Mutex<T>` are the thread-safe versions: an atomic reference count, and a lock.

The compiler knows which types are safe to move to another thread (`Send`) or to share between threads (`Sync`), and it rejects anything else. Here is `Rc` handed to a thread:

```rust
use std::rc::Rc;

fn main() {
    let shared = Rc::new(vec![1, 2, 3]);
    let handle = std::thread::spawn(move || shared.len());
    println!("{}", handle.join().unwrap());
}
```

```text
error[E0277]: `Rc<Vec<i32>>` cannot be sent between threads safely
 --> e5_rc_across_threads.rs:5:37
  |
5 |     let handle = std::thread::spawn(move || shared.len());
  |                  ------------------ -------^^^^^^^^^^^^^
  |                  |                  |
  |                  |                  `Rc<Vec<i32>>` cannot be sent between threads safely
  |                  |                  within this `{closure@e5_rc_across_threads.rs:5:37: 5:44}`
  |                  required by a bound introduced by this call
  |
  = help: within `{closure@e5_rc_across_threads.rs:5:37: 5:44}`, the trait `Send` is not implemented for `Rc<Vec<i32>>`
```

(The full message adds notes pointing at the closure and at the `Send` bound on `spawn`.) The program uses each tool once and times a computation split across threads.

```rust
//! Chapter 2.7: where values live, shared ownership, and threads that the compiler checks.

use std::cell::RefCell;
use std::rc::Rc;
use std::sync::{Arc, Mutex, mpsc};
use std::thread;
use std::time::Instant;

fn heavy_sum(xs: &[f64]) -> f64 {
    xs.iter().map(|x| x.sin() * x.cos()).sum() // enough work per element to keep a core busy
}

fn main() {
    // 1. A Vec keeps its elements on the heap and grows by reallocating
    let mut v: Vec<u64> = Vec::new();
    let mut caps = vec![v.capacity()];
    for i in 0..100 {
        v.push(i);
        if v.capacity() != *caps.last().unwrap() {
            caps.push(v.capacity());
        }
    }
    println!("1. capacities while pushing 100 items: {caps:?}");
    println!(
        "   sizes on the stack: u64 {} B, Vec {} B, Box<[u64; 1000]> {} B",
        size_of::<u64>(),
        size_of::<Vec<u64>>(),
        size_of::<Box<[u64; 1000]>>()
    );

    // 2. Rc: several owners in one thread; RefCell: mutation checked at run time
    let log = Rc::new(RefCell::new(Vec::new()));
    let writer = Rc::clone(&log);
    writer.borrow_mut().push("trained");
    log.borrow_mut().push("saved");
    println!(
        "2. owners {}, log {:?}",
        Rc::strong_count(&log),
        log.borrow()
    );

    // 3. Scoped threads borrow the data directly; the work splits across the cores
    let xs: Vec<f64> = (0..20_000_000).map(|i| i as f64 * 1e-6).collect();
    for threads in [1, 2] {
        let t0 = Instant::now();
        let chunk = xs.len().div_ceil(threads);
        let total: f64 = thread::scope(|s| {
            let handles: Vec<_> = xs
                .chunks(chunk)
                .map(|c| s.spawn(move || heavy_sum(c)))
                .collect();
            handles.into_iter().map(|h| h.join().unwrap()).sum()
        });
        println!(
            "3. {threads} thread(s): sum {total:.6} in {:.0} ms",
            t0.elapsed().as_secs_f64() * 1000.0
        );
    }

    // 4. Arc + Mutex: shared, mutable state across threads
    let counter = Arc::new(Mutex::new(0u64));
    let handles: Vec<_> = (0..4)
        .map(|_| {
            let c = Arc::clone(&counter);
            thread::spawn(move || {
                for _ in 0..10_000 {
                    *c.lock().unwrap() += 1;
                }
            })
        })
        .collect();
    for h in handles {
        h.join().unwrap();
    }
    println!(
        "4. four threads x 10,000 increments = {}",
        counter.lock().unwrap()
    );

    // 5. Channels: threads send results instead of sharing memory
    let (tx, rx) = mpsc::channel();
    for id in 0..3 {
        let tx = tx.clone();
        thread::spawn(move || tx.send((id, id * id)).unwrap());
    }
    drop(tx); // the receiver stops when every sender is gone
    let mut got: Vec<(i32, i32)> = rx.iter().collect();
    got.sort();
    println!("5. received {got:?}");
}
```

Output of `cargo run --release --bin memory` (run 4 of 4):

```text
1. capacities while pushing 100 items: [0, 4, 8, 16, 32, 64, 128]
   sizes on the stack: u64 8 B, Vec 24 B, Box<[u64; 1000]> 8 B
2. owners 2, log ["trained", "saved"]
3. 1 thread(s): sum 416734.329135 in 198 ms
3. 2 thread(s): sum 416734.329135 in 116 ms
4. four threads x 10,000 increments = 40000
5. received [(0, 0), (1, 1), (2, 4)]
```

**Reading it.** An empty `Vec` allocates nothing (capacity 0). The first push reserved room for 4, and each time it filled up the capacity doubled: 8, 16, 32, 64, 128. Doubling means each element is copied a constant number of times on average, and `Vec::with_capacity(n)` avoids the copies when the size is known. On the stack a `Vec` is just 24 bytes, a pointer, a length and a capacity, and a `Box` of a thousand numbers is one 8-byte pointer: moving either moves only those few bytes, never the data. That is why moves are cheap.

`Rc::clone` copied the pointer and raised the count to 2, and both handles wrote into one log through `RefCell::borrow_mut`, which panics if two mutable borrows ever overlap. It is the borrowing rule checked at run time, for the rare cases the compiler cannot prove.

Scoped threads (`thread::scope`) may borrow local data, here two halves of `xs`, because the scope guarantees that every thread finishes before the data can be freed. Over four runs one thread took 198 to 233 ms and two took 112 to 149 ms, between 1.4 and 1.9 times faster on this noisy two-core machine, with the same sum to six decimals. The `Mutex` counter reached exactly 40,000, since every increment happened under the lock; without a lock the program would not compile, because a plain `u64` cannot be shared mutably across threads. The channel collected the three results in whatever order the threads finished, which is why the program sorts them. Together these rules are what Rust calls *fearless concurrency*: data races are compile errors, not intermittent bugs. Deadlocks and logic errors remain possible; the compiler rules out only unsynchronized access to the same memory.

## [L4] Performance

Rust is fast when three things line up, and each is easy to get wrong:

1. **The build.** `cargo build` makes a *debug* build: no optimization, every overflow checked, quick to compile. `cargo build --release` turns the optimizer on. Benchmarks of debug builds measure nothing useful.
2. **The code.** Bounds checks on `xs[i]`, dependencies between loop iterations, and allocation all decide how much of the hardware's speed a loop can use.
3. **The target.** By default the compiler targets the oldest 64-bit x86 processors, whose vector instructions are 128 bits wide. A modern CPU has 256-bit (AVX2) or 512-bit (AVX-512) instructions, which the compiler uses only when told to, for example with `RUSTFLAGS="-C target-cpu=native"`. The resulting program may crash on an older processor.

The program computes one sum of squares over 10 million numbers in four ways, and was run as a debug build, a release build and a release build for the native CPU.

```rust
//! Chapter 2.7: debug against release builds, and what bounds checks cost.

use std::hint::black_box;
use std::time::Instant;

type Kernel = fn(&[f64]) -> f64;

#[allow(clippy::needless_range_loop)] // the index loop is the point of this example
fn by_index(xs: &[f64]) -> f64 {
    let mut s = 0.0;
    for i in 0..xs.len() {
        s += xs[i] * xs[i]; // checked: panics if i were out of range
    }
    s
}

fn by_iterator(xs: &[f64]) -> f64 {
    xs.iter().map(|x| x * x).sum()
}

#[allow(clippy::needless_range_loop)]
fn unchecked(xs: &[f64]) -> f64 {
    let mut s = 0.0;
    for i in 0..xs.len() {
        // SAFETY: i < xs.len() by the loop bound
        let x = unsafe { *xs.get_unchecked(i) };
        s += x * x;
    }
    s
}

#[allow(clippy::needless_range_loop)]
fn eight_lanes(xs: &[f64]) -> f64 {
    let mut acc = [0.0f64; 8]; // independent sums the compiler can keep in vector registers
    let (chunks, tail) = xs.as_chunks::<8>(); // [f64; 8] blocks, then the leftover elements
    for c in chunks {
        for k in 0..8 {
            acc[k] += c[k] * c[k];
        }
    }
    acc.iter().sum::<f64>() + tail.iter().map(|x| x * x).sum::<f64>()
}

fn main() {
    let profile = if cfg!(debug_assertions) {
        "debug"
    } else {
        "release"
    };
    let xs: Vec<f64> = (0..10_000_000).map(|i| (i % 1000) as f64 * 0.001).collect();
    let fns: [(&str, Kernel); 4] = [
        ("index loop", by_index),
        ("iterator", by_iterator),
        ("get_unchecked", unchecked),
        ("eight accumulators", eight_lanes),
    ];
    for (name, f) in fns {
        let mut best = f64::INFINITY;
        let mut out = 0.0;
        for _ in 0..5 {
            let t0 = Instant::now();
            out = black_box(f(black_box(&xs)));
            best = best.min(t0.elapsed().as_secs_f64() * 1000.0);
        }
        println!("{profile:<7} {name:<19} sum {out:.1}  {best:7.2} ms");
    }
}
```

Output of `cargo run --bin perf`, then `cargo run --release --bin perf`:

```text
debug   index loop          sum 3328335.0    67.62 ms
debug   iterator            sum 3328335.0    80.85 ms
debug   get_unchecked       sum 3328335.0    88.26 ms
debug   eight accumulators  sum 3328335.0    63.21 ms
release index loop          sum 3328335.0    13.29 ms
release iterator            sum 3328335.0    13.80 ms
release get_unchecked       sum 3328335.0    13.41 ms
release eight accumulators  sum 3328335.0     5.96 ms
```

Output of the release build compiled with `RUSTFLAGS="-C target-cpu=native"`:

```text
release index loop          sum 3328335.0    11.69 ms
release iterator            sum 3328335.0    11.60 ms
release get_unchecked       sum 3328335.0    11.80 ms
release eight accumulators  sum 3328335.0     4.04 ms
```

For comparison, the same sum in Python (`ch2_7_sumsq_python.py`):

```python
"""Chapter 2.7: the sum of squares of perf.rs, in a Python loop and in NumPy."""

import time
from collections.abc import Callable

import numpy as np

xs = [(i % 1000) * 0.001 for i in range(10_000_000)]
arr = np.array(xs)


def python_loop() -> float:
    s = 0.0
    for x in xs:
        s += x * x
    return s


def best_ms(fn: Callable[[], float], repeat: int) -> tuple[float, float]:
    times, out = [], 0.0
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = fn()
        times.append(time.perf_counter() - t0)
    return 1000 * min(times), out


for name, fn, reps in [
    ("python loop", python_loop, 3),
    ("numpy (a * a).sum()", lambda: float((arr * arr).sum()), 5),
    ("numpy dot(a, a)", lambda: float(arr @ arr), 5),
]:
    ms, out = best_ms(fn, reps)
    print(f"{name:<20} sum {out:.1f}  {ms:8.2f} ms")
```

Output:

```text
python loop          sum 3328335.0    164.63 ms
numpy (a * a).sum()  sum 3328335.0     28.73 ms
numpy dot(a, a)      sum 3328335.0      2.17 ms
```

![One sum of squares, seven ways: from a Python loop to tuned Rust. ch2_7_sumsq.csv · built by ch2_7_chart_csv.py from the saved outputs perf.out, perf_native.out and ch2_7_sumsq_python.out](images/07-1-one-sum-of-squares-seven-ways.png)

*ch2\_7\_sumsq.csv · built by ch2\_7\_chart\_csv.py from the saved outputs perf.out, perf\_native.out and ch2\_7\_sumsq\_python.out*

**Reading it.** Every version computed the same sum, 3,328,335.0. Over four runs of each build, the debug build took 53 to 68 ms for the index loop and the eight accumulators and 77 to 88 ms for the iterator and the unchecked version, whose iterator adapters and method calls are layers of small functions that only the optimizer collapses. The release build ran the three single-total loops in 5.6 to 14.6 ms. So never time a debug build, and never conclude from one that an abstraction is slow.

Bounds checks cost nothing measurable here. The checked index loop, the iterator and `get_unchecked` ran within a millisecond of each other in three of the four default runs and in every native run, because the compiler proves `i < xs.len()` from the loop bound and removes the check. In the other default run the index loop, timed first, took 10.2 ms and the other two 5.6 ms; the native build, compiled from the same source, shows no such gap in any run, so the check is not the cause. The `unsafe` version bought nothing and gave up a guarantee, which is the usual outcome: reach for `unsafe` only when a measurement shows a check that the compiler cannot remove.

What mattered was the loop's shape and the target. The first three versions add every square into one variable, so each addition waits for the one before, and the loop runs at the speed of one addition at a time. Eight separate accumulators break that chain: 2.9 to 8.1 ms with the default target and 3.5 to 4.9 ms when the compiler may use this CPU's AVX-512 instructions, which hold eight float64 values each. In every run they were 1.7 to 3.1 times faster than the fastest single-total loop of the same build. (The compiler will not reorder the single-accumulator sum by itself, because floating-point addition is not associative and the reordered result could differ in the last bits.) The native version reads the 80 MB array at 16 to 23 GB/s, close to the single-core read speeds measured in chapter [2.3](03-numpy-and-vectorization.md), so memory now sets the pace. NumPy's `dot`, 2.0 to 3.2 ms, is still a little faster: it calls an optimized BLAS routine that chooses AVX-512 at run time and splits a vector this long across both cores.

The Python loop took 159 to 172 ms, more than ten times the plain release loops and over 30 times the tuned one; NumPy's `(a * a).sum()` took 23 to 29 ms because it writes a whole temporary array of squares first. The lesson for the rest of this guide is the one chapter [2.3](03-numpy-and-vectorization.md) started: write numeric code as whole-array operations when a library already has them, and write Rust when it does not, then measure, with release builds, the right target, and a loop shaped for the hardware.

## Summary

- Rust compiles to machine code with no garbage collector, and its compiler proves memory safety and freedom from data races before the program runs. Cargo builds, runs, tests and formats every project the same way.
- Variables are immutable unless declared `mut`. `if` and `match` are expressions, and `match` must be exhaustive. Integer overflow panics in debug builds and wraps in release builds; say which behaviour you want with `checked_`, `wrapping_` or `saturating_` methods.
- Ownership means one owner per value, which is freed when the owner goes out of scope. Assignment moves heap data, `clone()` copies it, and references borrow it: any number of `&T` or exactly one `&mut T`. The borrow checker's errors (E0382, E0499, E0502) each rule out a real class of memory bug.
- `Option` and `Result` make absence and failure part of the type, and `?` propagates errors in one character. An error enum can carry exactly what a person needs to fix the problem.
- Traits define shared behaviour. Generics give static dispatch, which can be inlined; trait objects (`dyn Trait`) give dynamic dispatch, which allows mixed collections. With the concrete type hidden, dynamic dispatch was about four times slower in a hot loop.
- Lifetimes relate how long references live. They make zero-copy parsing safe, and avoiding 8 million small `String` allocations made splitting the CSV 2.6 to 4.5 times faster.
- `cargo test` runs unit tests and the examples in documentation, `cargo clippy` lints, and `cargo fmt` formats.
- `Rc`, `RefCell`, `Arc` and `Mutex` cover shared ownership and mutation. Scoped threads borrow local data safely, and `Send` and `Sync` turn data races into compile errors.
- Speed needs a release build, a loop without a single long chain of dependent additions, and, where allowed, `target-cpu=native`. Bounds checks cost nothing measurable in simple loops. A tuned Rust loop came close to NumPy's BLAS `dot` and was over 30 times faster than a Python loop.

## Cheat sheet

| Task | Code |
| --- | --- |
| New project, run, test | `cargo new name`, `cargo run --release --bin prog`, `cargo test` |
| Lint and format | `cargo clippy -- -D warnings`, `cargo fmt` |
| Variables | `let x = 5;`, `let mut n = 0;`, `let km: f64 = 2.5;` |
| Function | `fn fare(km: f64) -> f64 { 3.0 + 1.3 * km }` |
| Branch on a value | `match x { 0 => "none", 1..=2 => "few", _ => "many" }` |
| Collections | `Vec<T>`, `HashMap<K, V>`, `String` and `&str`, slices `&v[a..b]` |
| Borrow | `&v` to read, `&mut v` to change, `v.clone()` for an independent copy |
| May be missing | `Option<T>`: `Some(x)`, `None`, `opt.map(f)`, `if let Some(x) = opt` |
| May fail | `Result<T, E>`: `Ok(x)`, `Err(e)`, `value?`, `.map_err(...)` |
| Parse text | `"4.2".parse::<f64>()`, `impl FromStr for MyType` |
| Custom error | `enum MyError { ... }` plus `impl Display` and `impl std::error::Error` |
| Trait | `trait Model { fn predict(&self, x: f64) -> f64; }`, `impl Model for Linear { ... }` |
| Generic or dynamic | `fn f<M: Model>(m: &M)` (static), `fn f(m: &dyn Model)` or `Box<dyn Model>` (dynamic) |
| Iterators | `v.iter().filter(\|x\| **x > 0.0).map(\|x\| x * x).sum::<f64>()` |
| Lifetimes | `fn longest<'a>(a: &'a str, b: &'a str) -> &'a str`, `struct View<'a> { s: &'a str }` |
| Tests | `#[cfg(test)] mod tests { #[test] fn works() { assert_eq!(f(1), 2); } }` |
| Shared ownership | `Rc::new`, `Rc::clone`, `RefCell::borrow_mut`; across threads `Arc` and `Mutex` |
| Threads | `thread::scope(\|s\| { s.spawn(\|\| work()); })`, `mpsc::channel()` |
| Benchmark honestly | release build, `std::hint::black_box`, best of several runs |
| Native instructions | `RUSTFLAGS="-C target-cpu=native" cargo build --release` |

## Exercises

The answer sketches cite `src/bin/exercises.rs`, whose saved output is `exercises.out` (run with `cargo run --release --bin exercises`).

**L2.**

1. Write `fn median(xs: &[f64]) -> Option<f64>` that leaves the caller's slice unchanged. Test it on an odd count, an even count and an empty slice.
2. The program in E0382 uses `a` after moving it. Fix it in three different ways, and say what each fix costs.
3. Add a variant to `ParseError` for an empty city name, return it from `from_str`, and add a unit test for it.

**L3.**

4. Add a third type, `Quadratic` (a + b·km + c·km²), that implements `Model`. Without writing any `mse` code, compare its error with the line's on the rides.
5. Write one generic function `argmax` that returns the index of the largest element for both a slice of `f64` and a slice of `&str`. Which trait bound does it need?
6. Write a zero-copy ride parser that keeps the city as a `&str` borrowed from the file's text. Compare its speed with the owned parser of the structs layer.

**L4.**

7. Compute the mean fare per city with two threads, each building its own `HashMap` from half the rides, then merge the two maps. Check the result against the sequential version, and explain the timing.
8. Measure pushing 10 million numbers into a `Vec` with and without `Vec::with_capacity`. Explain the difference using the capacities printed in the memory layer.

**Answer sketches.**

1. Copy the slice with `to_vec()`, sort it with `sort_by(f64::total_cmp)` (floats have no total order because of NaN, so plain `sort` does not compile for `f64`), and take the middle element or the mean of the two middle ones. The check prints `Some(2.0)`, `Some(2.5)` and `None` (line 1).
2. Clone (`let b = a.clone();`), which costs a second heap buffer and a copy. Borrow (`let b = &a;`), which costs nothing, but `a` must then outlive `b` and cannot be changed while `b` is in use. Or reorder the code so that `a` is no longer needed after the move. The compiler's help text proposed the first.
3. Add `EmptyCity` to the enum and a `Display` arm for it, then in `from_str` add `if f[1].is_empty() { return Err(ParseError::EmptyCity); }`. The test calls `"4,,x,1.0,9.0,5.0,card,3".parse::<Ride>()` and asserts that the result is `Err(ParseError::EmptyCity)`. Because `ParseError` derives `PartialEq`, the assertion is one line.
4. `impl Model for Quadratic` needs only `predict`; `mse` comes from the trait's default method. With c = 0 it reproduces the line exactly (MSE 0.5467); with c = 0.01 the error rises to 0.6462 (line 4). The fares are linear in distance within each city, so curvature does not help; what the line misses is the city.
5. The bound is `T: PartialOrd`, which both `f64` and `&str` implement. The check finds index 1 in both cases, 7.5 and "Porto" (strings compare alphabetically), and `None` for an empty slice (line 5).
6. `struct RideRef<'a> { city: &'a str, fare: f64 }`, filled from `split(',')` without collecting into a `Vec`. Over four runs it parsed the million lines in 99 to 108 ms against 250 to 286 ms for the owned loader, with the same Madrid mean of 7.0808 (line 6). The `RideRef` values cannot outlive the text they borrow from, which the compiler enforces.
7. Scoped threads each build a map from a chunk, and the main thread adds the two maps together; the means match the sequential ones exactly (line 7). It was faster here, 10.1 to 20.4 ms against 29 to 35 ms for the same sequential aggregation in the ride parser's runs, but by a factor that varied from 1.4 to 3.5, because the work per ride is tiny and memory-bound, and spawning, merging and converting city names eat into what the second core saves. Parallelism pays most when each thread has substantial work.
8. Without a preset capacity, pushing took 40.5 to 44.3 ms; with `with_capacity(10_000_000)` it took 31.2 to 34.4 ms (line 8). Growing by doubling reallocates about 22 times on the way to 10 million and copies each element about once on average, and the reallocated buffers must be fetched into memory. Reserve capacity whenever the size is known in advance.

## Interview questions

**L2. What problem does ownership solve, and how is it different from garbage collection?** It frees memory deterministically, at the end of the owner's scope, with no collector running in the background and no manual `free`. The compiler checks at compile time that nothing uses a value after its owner has freed it. A garbage collector instead finds unreachable objects at run time, at the cost of pauses and memory overhead.

**L2. What is the difference between `String` and `&str`?** `String` owns a growable, heap-allocated UTF-8 buffer. `&str` is a borrowed view (a pointer and a length) into a string stored somewhere else: a `String`, the program binary, or part of a file in memory. Functions should usually take `&str`, so that they accept both.

**L2. How does Rust handle errors?** Recoverable errors are values of type `Result<T, E>`, returned and propagated with `?`, and the signature shows which functions can fail. Unrecoverable bugs, such as an index out of bounds, panic. There are no exceptions that can fly out of any call.

**L3. When would you use a generic function and when a trait object?** Generics for performance and when the type is known at compile time: each use is specialized and can be inlined. Trait objects when values of different types must live together or the type is chosen at run time, accepting an indirect call per method.

**L3. Why does Rust need lifetime annotations?** When a function returns a reference that could come from several inputs, the compiler cannot infer how long the result may be used. The annotation states the relationship, and the compiler checks that callers respect it, which rules out dangling references.

**L4. How does Rust prevent data races?** A data race needs two threads accessing the same memory, at least one writing, without synchronization. The borrowing rule forbids shared mutable access in general, and the `Send` and `Sync` traits extend it across threads: types that are not thread-safe, such as `Rc`, cannot be moved or shared between threads at all. Shared mutation must go through types such as `Mutex` or atomics.

**L4. A colleague says Rust is slower than C++ because of bounds checking. How do you answer?** Measure. In simple loops the compiler removes the checks, and here the checked loop, the iterator and `get_unchecked` ran at the same speed. Where a check remains, iterators or one assertion before the loop usually remove it. Build settings, data layout and the target CPU mattered far more in this chapter's measurements.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | [The Rust Programming Language](https://doc.rust-lang.org/book/), Klabnik, Nichols and Krycho | "The book": the official, free introduction, written for the 2024 edition. |
| L2 | [Rust By Example](https://doc.rust-lang.org/rust-by-example/) | Short runnable examples for every language feature. |
| L3 | [Clippy's list of lints](https://rust-lang.github.io/rust-clippy/) | What each lint catches and why, such as the `needless_range_loop` seen above. |
| L4 | [The Rust Performance Book](https://nnethercote.github.io/perf-book/), Nicholas Nethercote and others | Build settings, profiling and the common performance pitfalls. |
| L4 | [The Rustonomicon](https://doc.rust-lang.org/nomicon/) | Unsafe Rust: what the compiler's guarantees rest on, and how to keep them in `unsafe` code. |
| L2 | [Announcing Rust 1.100.0](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) | The newest release when this chapter was written. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.6 PyTorch](06-pytorch.md) · [2.8 Numerical Rust →](08-numerical-rust.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
