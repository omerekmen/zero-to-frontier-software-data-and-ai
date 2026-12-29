# Part VI — Backend engineering with Rust: the code

The programs of the chapters of Part VI, one folder for each chapter. Every program stands next to its saved output
(`.out`), and every measured number in the text comes from one of these outputs.

## 6.1 The backend engineer's job: `ch6_1/`

Who is waiting, and for what? Begin with `python3.15 automat.py`, and guess how many pies should be ready before you look.
Then start the small backend by hand:

```bash
cd ch6_1/rides
cp -r ../evening /tmp/evening
cargo run --release -- server /tmp/evening 8080 12
```

In a second window, `curl -H 'authorization: Bearer ana-17' localhost:8080/things` asks what Ana has lost. No program needs a
package of others. Only the tests in Python need pytest.

**This code is for learning.** The server only listens to your own computer (`127.0.0.1`), and this is on purpose. Its badges
are words that everybody can write, nothing on the line is encrypted, and it keeps its shelf in its own memory. Do not open
it to a network. The chapters 6.3, 6.5, 6.9 and 6.10 replace these parts, one after the other.

| File | What it is |
| --- | --- |
| `automat.py` | A wall with little doors: how many guests wait, and how many pieces are thrown away |
| `plan.py` | Ana's half second in four versions, and what it helps to make one station faster |
| `talk.py` | Letters to the real server, then `kill -9`, a new server, and the worker |
| `life.py` | Where 5,000 letters spend their time in the house |
| `walls.py` | Three mistakes that the compiler refuses, and which crates are built again after a change |
| `real/measure.py`, `real/crates_io.json` | The backend of crates.io in numbers, and one year of its changes |
| `evening/` | Everything that Rides knows this evening, in three small files |
| `house.py` | What the other programs need: build the server, start it, and write letters to it |
| `exercises.py` | The programs and numbers behind some of the answers. It changes a copy of the server, and looks which tests notice it |
| `test_backend.py` | 11 tests |

The workspace `rides/` has eight crates, 25 tests, and contains no `unsafe`:

| Crate | What it is |
| --- | --- |
| `words` | The words that all parts share: guests, rides, things, days, and money |
| `accounts`, `trips`, `things` | Who is asking, whose ride it was, how long we keep something, and what it costs to bring it home |
| `door` | A very small piece of HTTP |
| `kept` | First stored, then told: tickets, receipts, and one truck to the disk for many. The example `truck` measures it |
| `watch` | How long each station takes |
| `rides` | The office, the server and the worker. The example `half_second` plays the four versions |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about three minutes. It uses the port 8080 for a moment. The times
come from our computer, and will be others on yours. The file `rust-toolchain.toml` asks for Rust 1.100.1, and `rustup` loads
it if it is missing.

The numbers in `real/crates_io.json` are not made anew. For this, you need a clone of crates.io with its history since
December 2025, and then `python3.15 -I real/measure.py CLONE`. It reads files and the history, and never starts anything.

## 6.2 Async Rust: `ch6_2/`

Who wakes him up, and what does he hold until then? Begin with the street. It is a whole runtime in about 200 lines, and
needs no package of others:

```bash
cd ch6_2/street
cargo run --release --example crowd
```

Guess first: if ten thousand people each need a quarter of a second, and there is one thread for all of them, when does the
last one have his answer? Then start the house of Rides, in which everybody has a task instead of a thread:

```bash
cd ch6_2/rides
cp -r ../../ch6_1/evening /tmp/evening
cargo run --release -- server /tmp/evening 8080 12 250
```

The last number is how many milliseconds the bank needs. Try 3000. With Ctrl+C, the server closes its door, and lets
everybody inside have his answer first.

**This code is for learning, too.** The server only listens to your own computer (`127.0.0.1`). It has limits for time and
for guests now, but its badges are still words that everybody can write, and nothing on the line is encrypted. Do not open
it to a network.

The folder `ch6_1` has to stand next to `ch6_2`. Five of its crates have moved in without a change, and the old truck runs
in the comparison.

| Folder or file | What it is |
| --- | --- |
| `street/` | Sleepers, a slate and one who knocks, without any package. The examples: `crowd`, `knocks`, `trace`, `sizes`, `moved`, `gap`. 7 tests |
| `refused/` | Four small programs that the compiler does not accept, or warns about, and what it says |
| `rides/` | The house of Rides with Tokio. 18 tests, and no `unsafe` |
| `house.py`, `talk.py` | Build and start both servers, and an evening with the new one: two taps, a tunnel, a slow bank, and going home |
| `strangers.py` | 5,000 strangers who write one sign every four seconds, in the old house and in the new one |
| `others.py` | The same wish in Python, where a sleeper is woken up once more before he has to go |
| `exercises.py` | Changes a copy of the server, and looks who notices it |
| `test_async.py` | 11 tests |

| Crate in `rides/` | What it is |
| --- | --- |
| `archive` | The truck, now with a driver by profession. The example `crowd` compares it with the old one, and `amateur` shows what happens without him |
| `city` | Stand-ins for the bank and the couriers, who need their time. In a test, one of their letters can be late |
| `rides` | The office and the server. The examples: `stops`, `half_letter`, `clerk`, `locked_out`, `heart`, `greedy`, `beds`, `burst` |

`sh run_all.sh python3.15 /tmp/out` repeats everything in about eight minutes. Most of the times are waiting, and some of
them measure this computer with its two cores, so they will be others on yours.

One package comes from others, [Tokio](https://tokio.rs) 1.53.4, with twelve small ones behind it. The `~1.53` in
`Cargo.toml` stays on a line that is repaired until September 2027, and `.cargo/config.toml` tells cargo to pass over
everything that is younger than two weeks.

## Versions

Rust 1.100.1, Tokio 1.53.4 and Python 3.15.2 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon,
2.30 GHz). The Python files pass `ruff format`, `ruff check` and `mypy --strict`, and the Rust files pass `cargo fmt` and
`cargo clippy`. The Python tests come from pytest 9.2.0.
