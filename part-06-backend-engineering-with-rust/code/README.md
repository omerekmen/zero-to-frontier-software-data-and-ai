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

## Versions

Rust 1.100.1 and Python 3.15.2 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon, 2.30 GHz). The
Python files pass `ruff format`, `ruff check` and `mypy --strict`, and the Rust files pass `cargo fmt` and `cargo clippy`.
The tests of 6.1 come from pytest 9.2.0.
