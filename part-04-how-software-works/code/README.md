# Part IV — How software works: the code

The programs of the chapters 4.1 to 4.12, one folder for each chapter. Every program stands next to its
saved output (`.out`), and every measured number in the text comes from one of these outputs.

## 4.1 What an application is: `ch4_1/`

| File | What it is |
| --- | --- |
| `rides.py` | The smallest Rides: a server with an API and a database in one file |
| `page.html` | Its front end, which `rides.py` sends to the browser |
| `between.py` | Stands between the browser and the server, and prints every message; `between.out` is one visit with one tap, `database.out` the ride in the database afterwards |
| `trust.sh` | Four orders that do not come from the page, sent with `curl` |
| `far.py` | How long the phone waits when the server is far away; writes `far.csv`, the data of the chart. The four runs are in `runs/`, and `far.out` is the last one |
| `stop.py` | What is left after a crash |
| `test_rides.py` | Ten tests |
| `exercises.py` | The answers of the exercises 6 to 8 |

Start the server with `uv run --no-project --python 3.15 python rides.py`, and open http://localhost:8000.
With the word `wifi` at the end, it also answers the other devices in your network. `between.py`, `trust.sh`,
`stop.py` and `exercises.py` use the port 8000 as well: the first two need the running server, the other two
start their own. `far.py` builds two virtual computers with a wire between them. It needs Linux and the rights
of the administrator, and one run takes a minute: `sudo python3.15 far.py`. The tests run with
`uv run --no-project --python 3.15 --with pytest pytest`.

## 4.2 How a computer runs a program: `ch4_2/`

| File | What it is |
| --- | --- |
| `tiny.py` | A computer with 24 boxes of memory and six instructions; `tiny.out` shows all of its 22 steps |
| `bytecode.py` | What Python makes of the line that computes a price |
| `fare.rs`, `listing.sh` | What Rust makes of the same line, for x86-64 and for ARM64 |
| `machine/` | A compiler in miniature (`src/lib.rs`, four tests), and seven programs that use it or measure the computer |
| `speeds.py` | The same price in Python, with and without its JIT compiler |
| `count.sh` | Counts the machine instructions for one price with Valgrind |
| `slow.py` | A small program for the profiler of Python; `slow.out` is what it found |
| `wide.rs`, `wide.sh` | One program for every x86-64 processor, and for those since about 2013 |
| `hello.rs`, `builds.sh`, `start.py` | How large a program is, and how long it needs to start |
| `statuses.sh` | Eight ways to end, and the number that a program leaves behind |
| `exercises.py`, `exercise_6.patch`, `exercise_9.rs`, `exercise_11.rs` | The answers of the exercises 3, 4, 6, 8, 9 and 11 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `machine/`:

| Program | What it shows |
| --- | --- |
| `formula` | The four steps of the compiler |
| `speeds` | Three ways to compute the same price |
| `latency` | How far away the memory is; writes `latency.csv`, the data of the chart |
| `branches` | What a wrong guess at an `if` costs |
| `places` | Where the stack, the heap and the program lie; with the word `deep`, it fills its stack until it crashes |
| `layout` | How large structs are, and four ways to add the same prices |
| `overflow` | A number that is too large |

Start one of them in the folder `machine/` with `cargo run --release --bin formula`. For the solution of
exercise 6, run `patch -p0 < ../exercise_6.patch` there, and then `cargo test`. `sh run_all.sh python3.15 /tmp/out`
repeats everything in a few minutes. It needs a Python with NumPy, Valgrind, `llvm-objdump`, 2 GB of free memory,
and the second processor family for Rust: `rustup target add aarch64-unknown-linux-gnu`. Your times will be
different, because they depend on the machine.

## 4.3 Operating systems: `ch4_3/`

| File | What it is |
| --- | --- |
| `bare.rs`, `hello.rs`, `calls.sh` | A program without any library, and how often programs ask the kernel before they have printed one line |
| `shell.py`, `test_shell.py` | The smallest shell, with pipes, and its seven tests; `shell.txt` are the commands for `shell.out` |
| `share.py` | A second process has a copy of everything, a second thread shares it |
| `schedule.py` | The worked example: three jobs, three rules |
| `fair.py` | A fair scheduler in a few lines |
| `turns.sh`, `late.sh` | Who runs when on one core, and how late a sleeping program wakes up; `runs/slices_*.csv` is the data of the chart |
| `address.py` | One virtual address, two processes, two places in the real memory |
| `fork.py` | How long it takes to copy a process |
| `hungry.py`, `killed.sh` | A greedy program, and how Linux ends it |
| `files.py` | What happens to a file when its names are deleted |
| `replace.py` | Two ways to write a new version of a file while others read it |
| `cold.sh`, `sick.sh`, `quota.sh`, `walls.py` | The page cache, four slow machines, a limit for the processor, and the price of a wall |
| `system/` | A Rust crate with ten programs and three tests |
| `exercises.py` | The answers of the exercises 2, 3, 4, 7, 8 and 9 |
| `run_all.sh`, `runs/` | Runs everything, and keeps the four rounds of every program with times; `runs/ranges.txt` holds the ranges of the text |

The programs of `system/`:

| Program | What it shows |
| --- | --- |
| `slices`, `late` | Who has the core; how long a sleep of one millisecond really is |
| `costs` | What it costs to ask the kernel, from a function call to a new process |
| `pages`, `crowd` | When memory is really there; how much 10,000 waiting threads need |
| `buffer`, `durable`, `cold` | Writing with and without a buffer; waiting for the disk; reading a file |
| `lend` | How Rust gives back what the kernel has lent |
| `requests` | Answers 200 requests, for `quota.sh` |

All of this needs Linux. The programs `address.py`, `killed.sh`, `cold.sh`, `quota.sh`, `late.sh`, `walls.py` and
`run_all.sh` also need the rights of the administrator (`sudo`), because they look at the real memory, set limits and
priorities, or empty the page cache. Run them on a machine for experiments, such as a virtual machine or the Linux of
WSL (chapter 0.9), and not on a server that others use. `bare.rs` is for processors of the family x86-64. `run_all.sh`
takes three minutes and needs strace, lsof, vmstat, 6 GB of memory and 1 GB on the disk. The shell reads commands from its input:
`python3.15 shell.py < shell.txt`.

## Versions

Python 3.15.2 and Rust 1.100.1 on Linux (Ubuntu 24.04), on a virtual machine with two cores (Intel Xeon, 2.30 GHz).
No program needs a package; only the tests need pytest, and two measurements need NumPy. The Python files pass
`ruff format`, `ruff check` and `mypy --strict`, and the Rust files pass `cargo fmt` and `cargo clippy`.
