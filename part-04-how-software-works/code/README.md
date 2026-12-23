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

## Versions

Python 3.15.2 on Linux (Ubuntu 24.04), on a machine with two cores (Intel Xeon, 2.30 GHz). No program needs a
package; only the tests need pytest. The Python files pass `ruff format`, `ruff check` and `mypy --strict`.
