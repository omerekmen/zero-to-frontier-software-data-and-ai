# Part V — Software design and construction: the code

The programs of the chapters of Part V, one folder for each chapter. Every program stands next to its saved output
(`.out`), and every measured number in the text comes from one of these outputs.

## 5.1 Programming paradigms: `ch5_1/`

Three colleagues at Rides write the same small program, and each of them thinks differently: Paula with a blackboard,
Oscar with boxes, and Fatma with sheets of paper. A fourth one, Selim, asks a database. Begin with
`python3.15 blackboard.py`, and guess its last line before you look. Then read `paula.py`, `oscar.py` and `fatma.py` next
to each other. No program needs a package. Only the tests need pytest, and `change/forget.py` needs mypy.

**This code is for learning.** It is short, so that you can compare the ways. A real program would keep its prices in one
place, and would say more when something goes wrong.

| File | What it is |
| --- | --- |
| `blackboard.py` | An answer that changes, although nobody has touched it |
| `paula.py`, `oscar.py`, `fatma.py`, `selim.py` | One evening in four ways: orders, objects, functions, and a question to SQLite |
| `evening.py` | The blackboard of Paula, step by step, and then all four answers |
| `million.py` | The same evening with a million rides |
| `meter.py` | One taximeter, built three times: as an object, as two functions, and without any memory |
| `calls.py` | What it costs to call a function, a method or a closure |
| `belt.py` | Two ways to send rides through two stations: all at once, or one after the other |
| `change/` | The programs of Oscar and Fatma before and after two changes; `cost.py` counts the places, and `forget.py` forgets one of them |
| `night.py` | A test that passes at 14 o'clock, and fails at 23 o'clock |
| `office.py`, `evening.csv` | A core that decides, and a thin shell that reads the file and prints the letter |
| `inherit.py` | A list that counts its rides, and counts wrong |
| `frozen.py` | Values that nobody can change, and how to get a new one |
| `exercises.py` | The programs and numbers behind the answers |
| `refused/` | Three Rust programs that must not compile; next to each of them stands what the compiler says |
| `test_styles.py` | 70 tests |

The crate `styles/` (three tests) needs no other crate, and contains no `unsafe`:

| File | What it is |
| --- | --- |
| `src/paula.rs`, `src/oscar.rs`, `src/fatma.rs` | The evening with a loop, with a trait, and with an enum and a chain of iterators |
| `src/dice.rs` | Random numbers that are the same in every run |
| `speed` | A million rides in the three ways |
| `weigh` | How many bytes a function, a closure and an object need |
| `answers` | The answers of the exercises 11 and 12 |

`sh run_all.sh python3.15 /tmp/out` repeats everything in one to two minutes. It needs a Python with pytest and mypy. The
folder `runs/` holds the four rounds of every program with times, and `runs/ranges.txt` the ranges. Your times will be
different, because they depend on the machine.

## Versions

Python 3.15.2 and Rust 1.100.1 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon, 2.10 GHz). The
Python files pass `ruff format`, `ruff check` and `mypy --strict`, and the Rust files pass `cargo fmt` and `cargo clippy`.
Only the three files in `refused/` do not compile, and this is their purpose.
