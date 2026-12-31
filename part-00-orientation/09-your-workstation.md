# 0.9 Your Workstation

[Contents](../README.md) · [Part 0](README.md) · [← 0.8 Roles and careers](08-roles-and-careers.md) · [0.10 From app to model →](10-from-app-to-model.md) · [Code](code/)

Four tools are enough to start this series: Python, managed by a project tool called uv, the language Rust, Git, and a code editor. The others join when a part needs them: Docker, which runs databases and other servers on your computer, Node.js for the front end, and a GPU for neural networks. This chapter installs and checks each one. The commands were tested on Linux with uv 0.13, Python 3.15, Rust 1.100, Docker 29 and Node.js 26; macOS and Windows variants are given where they differ.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | Steps 1–4 | Run every Python and Rust listing in the series |
| L2 | + Steps 5–8, the check of all tools, safe packages, project layout | Run databases, web tools and GPU training on your own computer or in the cloud, in an organized repository, and keep harmful packages away |
| L3 | + Choosing packages, reproducibility habits | Judge a package before you trust it, and get the same results months later, on another machine |

## [L1] What you need, and when

| Tool | What it is for | Needed from |
| --- | --- | --- |
| uv | Installs Python and packages, and keeps each project's dependencies separate | Now |
| A code editor | Writing code; VS Code with the Python and rust-analyzer extensions is a popular free choice | Now |
| Git | Saving versions of your code and sharing it | Now |
| Jupyter | Interactive notebooks for exploring data and math | Part I |
| Rust (rustup, cargo) | Building and running the Rust listings | Part II (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)) |
| Docker | Running databases and other servers on your computer without installing them | Part VI |
| PostgreSQL and Redis | The database and the cache of the Rides backend; both run in Docker | Part VI |
| Node.js | Running and building JavaScript and TypeScript | Part VII |
| A GPU | Training neural networks in reasonable time | Part XIII |

Install a tool when you reach the part that needs it. A tool that waits on your computer for half a year is out of date when you open it.

On Windows, parts of this series need a Linux command line (chapter [4.4](../part-04-how-software-works/04-linux-and-the-shell.md)). Windows brings one along: open PowerShell as administrator, run `wsl --install`, and restart the computer.

## [L1] Step 1: Python with uv

uv is a fast tool that installs Python itself, creates an isolated environment for each project, and records exact package versions so results can be reproduced.

```bash
# macOS and Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Before you add the first package, let uv pass over every version that is younger than two weeks. The section “Safe packages” below shows the line and the reason. It takes a minute, and it keeps most harmful packages away from your computer.

Create a project for the series and add the core packages:

```bash
uv init ai-series          # creates pyproject.toml, README.md and src/ai_series/
cd ai-series
uv add numpy scikit-learn  # adds packages and records exact versions in uv.lock
uv add pandas matplotlib jupyterlab
uv run jupyter lab         # opens notebooks in your browser
```

`uv run` executes a command inside the project's environment, so you never need to activate it by hand. If your computer has no suitable Python, uv downloads one.

## [L1] Step 2: Check your Python setup

Save this as `check_setup.py` in the project folder and run `uv run python check_setup.py`.

```python
"""Check that the Python side of your workstation is ready (file: check_setup.py)."""
import platform
import sys

import numpy as np
import sklearn

print(f"Python       {platform.python_version()} on {platform.system()} {platform.machine()}")
print(f"NumPy        {np.__version__}")
print(f"scikit-learn {sklearn.__version__}")

# A tiny end-to-end test: solve a least-squares problem and check the answer.
X = np.array([[1.0, 1.0], [1.0, 2.0], [1.0, 3.0]])
y = np.array([1.0, 2.0, 3.0])
w, *_ = np.linalg.lstsq(X, y, rcond=None)
assert np.allclose(w, [0.0, 1.0]), w
print("Linear algebra works: fitted y = 0 + 1 * x")

# Optional: is a GPU visible to PyTorch?
try:
    import torch
    print(f"PyTorch      {torch.__version__}; CUDA GPU available: {torch.cuda.is_available()}")
except ImportError:
    print("PyTorch      not installed yet (needed from Part XIII; see the GPU section)")

sys.exit(0)
```

Output on the test machine (your version numbers may be newer):

```text
Python       3.15.2 on Linux x86_64
NumPy        2.5.5
scikit-learn 1.10.0
Linear algebra works: fitted y = 0 + 1 * x
PyTorch      2.15.0+cpu; CUDA GPU available: False
```

## [L1] Step 3: Rust

rustup installs and updates the Rust compiler (rustc) and its build tool and package manager (cargo).

```bash
# macOS and Linux
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
# Windows: download and run rustup-init.exe from https://rustup.rs

cargo new hello-rust
cd hello-rust
cargo run
```

```text
Hello, world!
```

Run `rustup update` from time to time to get the latest stable compiler. `cargo test` runs a crate's tests, and `cargo clippy` checks for common mistakes and non-idiomatic code.

## [L1] Step 4: Git

Install Git from git-scm.com (on macOS, `xcode-select --install` also provides it; on Ubuntu, `sudo apt install git`). Then introduce yourself once, and put the series project under version control:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"

cd ai-series
git init
printf ".venv/\ntarget/\nnode_modules/\ndata/\n.env\n__pycache__/\n.ipynb_checkpoints/\n" > .gitignore
git add .
git commit -m "Start the AI series workspace"
```

The `.gitignore` file keeps environments, build outputs, downloaded datasets and files with passwords (.env) out of the repository. Commit `uv.lock` and `Cargo.lock` for applications, so others get exactly your versions.

## [L2] Step 5: Docker

From Part VI on, this series uses servers: first databases, later message brokers and monitoring tools. Installing each of them by hand is slow, and removing them is worse. **Docker** solves this with containers. A **container** is a program that runs separated from the rest of your computer. It starts from an **image**, a package that holds the program and everything that it needs. You download an image once, start it with one command, and when you delete the container, nothing stays behind.

Install [Docker Desktop](https://docs.docker.com/get-docker/) on macOS and Windows, or Docker Engine on Linux. Docker Desktop is free for personal use, for learning and for small companies. Larger companies need a paid plan. Then check it:

```bash
docker run --rm hello-world   # downloads a tiny image, runs it, and removes the container
```

The answer starts with `Hello from Docker!` and explains what has just happened. Chapter 9.4 shows how containers work inside.

## [L2] Step 6: PostgreSQL and Redis

The Rides backend needs a database and a fast cache. Save this file as `compose.yaml` in the project folder. It describes both servers together:

```yaml
services:
  db:
    image: postgres:19
    environment:
      POSTGRES_PASSWORD: rides            # fine on your own computer, never on a server
    ports: ["127.0.0.1:5432:5432"]        # reachable from this computer only
    volumes: ["db:/var/lib/postgresql"]   # the data outlives the container
    healthcheck:
      test: pg_isready --host localhost --username postgres
      interval: 2s
      retries: 30
  cache:
    image: redis:8.12
    ports: ["127.0.0.1:6379:6379"]
    healthcheck:
      test: redis-cli ping
      interval: 2s
      retries: 30
volumes:
  db:
```

Now start both servers, ask each of them for something, and stop them again:

```bash
docker compose up --detach --wait
docker compose exec db psql --username postgres --command "SELECT 6 * 7 AS answer"
docker compose exec cache redis-cli SET driver:17 "Lisbon" EX 60
docker compose exec cache redis-cli GET driver:17
docker compose down
```

```text
 answer 
--------
     42
(1 row)

OK
Lisbon
```

- `--detach` starts the servers in the background, and `--wait` waits until their health checks succeed.
- `EX 60` tells Redis to forget the value after 60 seconds. This is what a cache is for (chapter [6.8](../part-06-backend-engineering-with-rust/08-caching.md)).
- `docker compose down` deletes the containers and keeps the volume `db` with the data of PostgreSQL. With `--volumes` it deletes the data too.
- Many older guides mount the volume at `/var/lib/postgresql/data`. Since version 18 the right place is `/var/lib/postgresql`.

The commands were tested with the official images, which held PostgreSQL 19.0 and Redis 8.12.2.

## [L2] Step 7: Node.js

A browser runs JavaScript. **Node.js** runs it outside the browser, and the tools of the front end are built on it. This series uses the newest version with long-term support, which is 26. The small tool fnm installs it, and lets every project keep its own version:

```bash
curl -fsSL https://fnm.vercel.app/install | bash   # Linux
brew install fnm                                   # macOS, with Homebrew
winget install Schniz.fnm                          # Windows
```

The script for Linux also prepares your shell. On macOS, add the line `eval "$(fnm env --use-on-cd --shell zsh)"` to the file `~/.zshrc`. For PowerShell, the [fnm guide](https://github.com/Schniz/fnm#shell-setup) shows the matching line. Then open a new terminal, and save this file as `hello.ts`:

```typescript
const city: string = "Lisbon";
console.log(`Hello from ${city}, with Node.js ${process.versions.node}`);
```

```bash
fnm install 26
node hello.ts
```

```text
Hello from Lisbon, with Node.js 26.15.1
```

The file is written in TypeScript, which is JavaScript with types. Node.js runs it directly: it removes the types and does not check them. Checking them is the job of the TypeScript compiler (chapter 7.4).

## [L2] Step 8: GPUs

Neural networks from Part XIII onward train far faster on a GPU. You have four options:

| Option | Cost | Good for | Notes |
| --- | --- | --- | --- |
| Free cloud notebooks (for example Google Colab or Kaggle) | Free tiers with usage limits | Learning, small models | No setup; sessions time out |
| Your own NVIDIA GPU | Hardware purchase | Daily experimentation | Uses CUDA; the most widely supported option |
| Apple-silicon Mac | Already owned, for many | Small and medium models | PyTorch supports Apple GPUs through its MPS backend |
| Rented cloud GPUs | Per hour | Larger training runs | Remember to shut machines down when finished |

**Installing PyTorch.** `uv add torch` works on many platforms; for a specific CUDA version, use the command generated by the selector on pytorch.org. To check that a GPU is visible, run `nvidia-smi` (NVIDIA only), then rerun `check_setup.py`, which reports whether PyTorch can see a CUDA GPU. The test machine for this series has no GPU, so GPU output is not shown here; chapter [2.6](../part-02-programming-and-tools/06-pytorch.md) covers PyTorch devices in detail.

## [L2] Check all tools at once

The script `check_tools.py` asks every tool for its version, and tries to reach the two servers. It needs no packages:

```python
"""Which tools of the series does this computer have? (file: check_tools.py)"""

import re
import shutil
import socket
import subprocess

TOOLS: list[tuple[str, str, str | int]] = [
    # needed from, name, and a command that prints the version, or the port of a server
    ("now", "uv", "uv --version"),
    ("now", "Git", "git --version"),
    ("Part II", "Rust", "rustc --version"),
    ("Part VI", "Docker", "docker --version"),
    ("Part VI", "Docker Compose", "docker compose version"),
    ("Part VI", "PostgreSQL", 5432),
    ("Part VI", "Redis", 6379),
    ("Part VII", "Node.js", "node --version"),
    ("Part XIII", "NVIDIA GPU", "nvidia-smi --version"),
]


def version(command: str) -> str:
    program, *options = command.split()
    if (path := shutil.which(program)) is None:
        return "not found"
    run = subprocess.run([path, *options], check=False, capture_output=True, text=True)
    number = re.search(r"\d+(\.\d+)+", run.stdout)
    return number[0] if number else "installed, but gives no version"


def answer(port: int) -> str:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
    except OSError:
        return "not running"
    return f"running on port {port}"


for part, name, how in TOOLS:
    found = answer(how) if isinstance(how, int) else version(how)
    print(f"{part:10} {name:15} {found}")
```

On the test machine, with both servers running, `uv run python check_tools.py` prints:

```text
now        uv              0.13.13
now        Git             2.43.0
Part II    Rust            1.100.1
Part VI    Docker          29.9.3
Part VI    Docker Compose  5.7.1
Part VI    PostgreSQL      running on port 5432
Part VI    Redis           running on port 6379
Part VII   Node.js         26.15.1
Part XIII  NVIDIA GPU      not found
```

## [L2] Safe packages

A package is code from people whom you do not know. It runs with all the rights of your account, so it can read your files, your passwords and your keys. Some packages run code even earlier, while they are built or installed.

On August 20, 2026, attackers published new versions of three Rust crates, among them the popular `arrayref`. The account of their author had probably been stolen. The new versions needed another crate, and its build script loaded harmful code from the internet. The poisoned `arrayref` was online for 86 minutes ([Rust blog](https://blog.rust-lang.org/2026/08/20/supply-chain-attack-on-arrayref/)). Anybody who built a project in this time with the newest versions could get it. This is called a **supply-chain attack**: the attacker does not break into your project, but into something that your project uses.

Three habits keep most of this away.

**1. Wait two weeks.** The three crates were cleaned within two hours. So let others go first. All three package managers can pass over every version that is younger than 14 days. Write it once into the settings of your account:

```toml
# ~/.config/uv/uv.toml      (Windows: %APPDATA%\uv\uv.toml)
exclude-newer = "14 days"

# ~/.cargo/config.toml      (Windows: %USERPROFILE%\.cargo\config.toml)
[registry]
global-min-publish-age = "14 days"
```

For Node.js, run `npm config set min-release-age 14`. While this section was written, the crate `thiserror` got a new version, 2.0.24. Without the setting, `cargo add thiserror` took it 48 minutes later. With the setting, it took 2.0.21, and whoever asked for the new one got a clear answer:

```text
error: failed to select a version for the requirement `thiserror = "^2.0.24"`
  version 2.0.24 is too new (published 48 minutes ago, minimum age 14 days)
```

There is one good reason for an exception: a new version that repairs a security problem. The messages of the tools say how to allow it. The command `cargo install` does not look at the setting, so name the version there.

**2. Keep the lock file.** `uv.lock`, `Cargo.lock` and `package-lock.json` hold the exact version of every package, also of those that your packages bring along, and a checksum of its content. Commit them. If somebody changes a file in the registry later, its checksum no longer fits, and the tool refuses it. On a server, allow nothing that is not in the lock file: `uv sync --locked`, `cargo build --locked`, `npm ci`.

**3. Ask what is known.** Public databases collect the problems of published versions. These commands compare your lock file with them:

```bash
uv audit                              # still marked as experimental in uv 0.13
npm audit
cargo install cargo-audit --locked    # once
cargo audit
```

For a project with NumPy, LightGBM and Pillow, `uv audit` finds two problems (shortened):

```text
Found 2 known vulnerabilities and no adverse project statuses in 5 packages

lightgbm 4.7.0 has 1 known vulnerability:
- GHSA-fhjh-xqqj-cjf5
  No fix versions available

pillow 13.0.0 has 1 known vulnerability:
- GHSA-rr9w-vmjp-9cg9
  No fix versions available
```

Such a finding is a question: does it concern you? The first problem needs a model file that an attacker has prepared. So never load a model file from a stranger, and you can go on. The second one sits in `ImageMath`, a module of Pillow that this series does not use. The test machine cannot reach osv.dev, the database behind `uv audit`. PyPI, which lists the same problems, gave these answers.

**If it went wrong,** it is not enough to remove the package, because it may already have read everything. Use another computer to change every password and key that was on this one, and set this one up anew.

## [L2] A project layout for the series

```text
ai-series/
├── pyproject.toml      # Python dependencies, managed by uv
├── uv.lock             # exact versions, for reproducibility
├── compose.yaml        # PostgreSQL and Redis, from Part VI on
├── python/
│   └── ch12_01_linear_regression/
├── rust/               # a cargo workspace holding one crate per program
│   ├── Cargo.toml
│   └── linreg-rs/
├── web/                # front ends in TypeScript, from Part VII on
├── notebooks/
└── data/               # downloaded datasets, not committed to Git
```

This is the place for your own programs. The code of the chapters is on [GitHub](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai); `git clone` with this address brings it to your computer.

## [L3] Choose packages with care

With every package you trust some more people, and all the packages that they use. So look first. The script `look.py` asks the registry:

```python
"""Look at a package before you add it. (file: look.py)

python look.py pypi numpy
python look.py crates serde
python look.py npm vite
"""

import json
import re
import sys
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ADDRESSES = {
    "pypi": "https://pypi.org/pypi/{}/json",
    "crates": "https://crates.io/api/v1/crates/{}",
    "npm": "https://registry.npmjs.org/{}",
}


def read(registry: str, name: str) -> tuple[dict[str, str], dict[str, Any]]:
    """The versions with their dates, and what else the registry knows."""
    address = ADDRESSES[registry].format(name)
    request = Request(address, headers={"User-Agent": "look.py"})
    with urlopen(request, timeout=30) as reply:
        page = json.load(reply)
    if registry == "pypi":
        files = {v: f for v, f in page["releases"].items() if f}
        dates = {v: f[0]["upload_time_iso_8601"] for v, f in files.items()}
        links = (page["info"]["project_urls"] or {}).values()
        code = min((x for x in links if "github.com" in x), key=len, default=None)
        problems = ", ".join(p["id"] for p in page["vulnerabilities"])
        return dates, {"code": code, "known problems": problems or "none"}
    if registry == "crates":
        dates = {v["num"]: v["created_at"] for v in page["versions"]}
        code, users = (page["crate"][k] for k in ("repository", "recent_downloads"))
        return dates, {"code": code, "downloads in 90 days": f"{users:,}"}
    dates = {v: page["time"][v] for v in page["versions"]}
    return dates, {"code": page.get("repository", {}).get("url")}


def age(moment: str) -> str:
    gone = datetime.now(UTC) - datetime.fromisoformat(moment)
    days = gone.total_seconds() / 86400
    if days < 2:
        return f"{24 * days:.1f} hours"
    return f"{days:.0f} days" if days < 365 else f"{days / 365:.0f} years"


def main() -> None:
    registry, name = sys.argv[1:]
    try:
        dates, facts = read(registry, name)
    except HTTPError as error:
        sys.exit(f"{registry} gives no page for {name}: error {error.code}")
    # leave out trial versions such as 2.0.0-rc.1
    dates = {v: d for v, d in dates.items() if re.fullmatch(r"[\d.]+", v)} or dates
    first, last = min(dates, key=dates.__getitem__), max(dates, key=dates.__getitem__)
    print(f"{name} on {registry}: {len(dates)} versions")
    print(f"  first release, {first}, is {age(dates[first])} old")
    print(f"  last release, {last}, is {age(dates[last])} old")
    for fact, value in facts.items():
        print(f"  {fact}: {value}")


if __name__ == "__main__":
    main()
```

Three examples:

```text
$ python look.py crates thiserror
thiserror on crates: 95 versions
  first release, 1.0.0, is 7 years old
  last release, 2.0.24, is 0.8 hours old
  code: https://github.com/dtolnay/thiserror
  downloads in 90 days: 696,274,955

$ python look.py pypi pillow
pillow on pypi: 105 versions
  first release, 1.0, is 16 years old
  last release, 13.0.0, is 68 days old
  code: https://github.com/python-pillow/Pillow
  known problems: GHSA-rr9w-vmjp-9cg9

$ python look.py pypi numppy
pypi gives no page for numppy: error 404
```

The questions to ask:

| Question | Good sign | Be careful |
| --- | --- | --- |
| Is the name right? | Copied from the page of the project | One letter away from a known name |
| How old is it? | More than six months | The first release came some days ago |
| How many people use it? | Tens of thousands of downloads in 90 days | A few hundred |
| Where is the code? | In a public repository | No link |
| What does it bring along? | A few known packages; `uv tree` and `cargo tree` show them | Dozens that nobody knows |
| Does it run code while it is built? | No `build.rs`, or a short one | A script that loads something from the internet |
| Do you need it? | It saves you months of work | Thirty lines of your own would do |

The last question matters most. A package that you do not use cannot hurt you. In this series, 35 of the 58 Rust packages use nothing from outside, because their chapters build everything from scratch. For every package that is added from now on, four rules hold:

- **Our own code first.** Packages from others are there for comparison, or for work that takes years, such as the DataFrames of Polars.
- **Old enough:** the package at least six months, its version at least 14 days.
- **Small packages only for comparison.** If a package has fewer than 10,000 downloads in 90 days, its source is searched first for network access, started programs and build scripts.
- **Checked before it is published:** every lock file is compared with the list of known problems.

These rules come from a mistake. Before December 23, 2026, chapter [12.14](../part-12-classical-machine-learning/14-recommender-systems/README.md) used a crate that was four days old and had been downloaded three times. Chapter [12.16](../part-12-classical-machine-learning/16-causal-inference/README.md) used one that brought along 17 more crates of the same person, most of them less than two weeks old. They were probably harmless, but nobody could know. Both chapters now do without them.

The folder `packages` in the code of Part 0 holds `look.py` and the exact Python versions that were checked. With `uv add -c python-3.15.txt numpy scikit-learn`, a project gets these versions and no others.

## [L3] Reproducibility habits

- **Lock versions:** commit `uv.lock`, and state library versions in experiment reports.
- **Fix random seeds** for NumPy, PyTorch and Python's own `random` module, and record them. Note that some GPU operations are still nondeterministic.
- **Separate code, data and results:** never edit raw data in place; write derived data and results to new files.
- **Keep notebooks for exploration,** and move anything you rely on into scripts or modules that can be tested.
- **Write down the hardware** for any timing you report, as every timing in this series does.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `uv: command not found` after installing | Open a new terminal, so the updated PATH takes effect |
| `ModuleNotFoundError` for a package you installed | Run through `uv run`, or check that you are inside the project folder |
| `cargo: command not found` | Open a new terminal, or run `source $HOME/.cargo/env` on macOS and Linux |
| Rust build fails while linking on Windows | Install the Visual Studio C++ build tools that rustup offers to install |
| `failed to connect to the docker API` | Docker is not running: start Docker Desktop, or run `sudo systemctl start docker` on Linux |
| `permission denied` from Docker on Linux | Run `sudo usermod -aG docker $USER`, then log out and in again. Members of this group have the power of an administrator |
| `failed to bind host port … address already in use` | Another program uses the port, often a PostgreSQL that is already installed. Stop it, or change the first of the two ports in `ports`, for example to `127.0.0.1:5433:5432` |
| `node: command not found` after `fnm install` | Your shell is not prepared for fnm: add the line from step 7 and open a new terminal |
| PyTorch reports no GPU on an NVIDIA machine | Check `nvidia-smi`, then install the PyTorch build that matches your CUDA driver |

## Summary

- uv manages Python, packages and exact versions per project; `uv run` runs commands inside the project.
- rustup installs Rust; `cargo run`, `cargo test` and `cargo clippy` cover daily work.
- Git versions your work; keep environments, build outputs, data and passwords out of the repository.
- Docker runs servers without installing them. One file, `compose.yaml`, describes PostgreSQL and Redis, and `docker compose up --detach --wait` starts both.
- fnm installs Node.js 26, which runs TypeScript files directly.
- Use free cloud notebooks or your own hardware for GPUs from Part XIII onward.
- Let new versions of packages wait for 14 days, keep the lock files, and ask for known problems with `uv audit`, `npm audit` and `cargo audit`.
- Lock versions, fix seeds and record hardware so your results can be reproduced.

## Try it

Complete steps 1 to 4, run `check_setup.py`, and commit the result. Then try the workstation on real code: run the tour of chapter [0.10](10-from-app-to-model.md), which needs only Python, and clone the code of the series, go to the folder of chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md), and run its Python listings and `cargo test`. Steps 5 to 8 can wait until a part needs them.

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.8 Roles and careers](08-roles-and-careers.md) · [0.10 From app to model →](10-from-app-to-model.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
