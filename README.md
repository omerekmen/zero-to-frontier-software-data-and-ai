# From Zero to Frontier: Software, Data and AI

**A guide from the first line of code to the edge of research.** Every method is explained in simple words, derived step by step, built from scratch in Python and in Rust, and compared with the standard libraries. The measured numbers in the text come from the programs in this repository.

92 of 262 chapters are written, with 1272 Python files, 169 Rust packages and 428 pictures. The [Roadmap](ROADMAP.md) shows the whole plan.

![Four foundations, then three tracks that meet in MLOps and architecture](images/roadmap-1-four-foundations-then-three-tracks-that.png)

## Start here

- **Everything is new to you:** [0.1 How to use this series](part-00-orientation/01-how-to-use-this-series.md), then [0.10 From app to model](part-00-orientation/10-from-app-to-model.md), which follows one taxi ride through a whole platform.
- **You need the mathematics:** [Part I](part-01-mathematical-foundations/README.md) starts at school level.
- **You want to program:** [2.1 Programming from zero](part-02-programming-and-tools/01-programming-from-zero.md) for Python, [2.7 Rust from zero](part-02-programming-and-tools/07-rust-from-zero.md) for Rust.
- **You work with data:** [Part III](part-03-data/README.md).
- **You want to know what happens behind an app:** [Part IV](part-04-how-software-works/README.md) opens the machine and the network.
- **You want to write code that others can change:** [Part V](part-05-software-design-and-construction/README.md) begins with [5.1 Programming paradigms](part-05-software-design-and-construction/01-programming-paradigms.md).
- **You want to build what answers an app:** [Part VI](part-06-backend-engineering-with-rust/README.md) has just begun, with [6.1 The backend engineer's job](part-06-backend-engineering-with-rust/01-the-backend-engineers-job.md).
- **You prepare for an interview:** [4.11 Data structures and algorithms](part-04-how-software-works/11-data-structures-and-algorithms.md) and [4.12 Algorithmic problem solving](part-04-how-software-works/12-algorithmic-problem-solving.md), and the interview questions at the end of every chapter.
- **You know the basics and want the methods:** [Part XII](part-12-classical-machine-learning/README.md), from linear regression to causal inference.

## The parts

| Part | Chapters | Status |
| --- | --- | --- |
| [0. Orientation](part-00-orientation/README.md) | 10 | Written, in review |
| [I. Mathematical foundations](part-01-mathematical-foundations/README.md) | 12 | Written, in review |
| [II. Programming and tools](part-02-programming-and-tools/README.md) | 11 | Written, in review |
| [III. Data](part-03-data/README.md) | 9 | Written, in review |
| [IV. How software works](part-04-how-software-works/README.md) | 12 | Written, in review |
| [V. Software design and construction](part-05-software-design-and-construction/README.md) | 13 | 13 of 13 written, in review |
| [VI. Backend engineering with Rust](part-06-backend-engineering-with-rust/README.md) | 18 | 9 of 18 written, in review |
| VII. Front-end engineering | 15 | Planned |
| VIII. Distributed systems and system design | 14 | Planned |
| IX. Infrastructure, DevOps and SRE | 12 | Planned |
| X. Data engineering | 12 | Planned |
| XI. Data platforms at scale | 9 | Planned |
| [XII. Classical machine learning](part-12-classical-machine-learning/README.md) | 16 | Written, in review |
| XIII. Neural networks | 11 | Planned |
| XIV. Deep learning architectures | 10 | Planned |
| XV. Reinforcement learning | 9 | Planned |
| XVI. Generative AI and LLMs | 18 | Planned |
| XVII. Building AI applications | 13 | Planned |
| XVIII. ML engineering and MLOps | 11 | Planned |
| XIX. Architecture and leadership | 12 | Planned |
| XX. Research and the frontier | 7 | Planned |
| XXI. Careers | 8 | Planned |

## How a chapter works

Every section carries a level. Read down to yours, and stop there.

| Level | For | You take away |
| --- | --- | --- |
| L1 | Newcomers | The idea in plain words and pictures |
| L2 | Juniors | Definitions, a worked example, working code |
| L3 | Mid-level engineers | How it works inside, and how to choose |
| L4 | Seniors | The theory, and what happens at scale |
| L5 | Architects | Trade-offs, cost and operation |
| L6 | Researchers | Proofs, recent papers and open problems |

## Run the code

The code of a chapter is in the folder `code` next to it, with a README. Install [uv](https://docs.astral.sh/uv/) and [Rust](https://rustup.rs) (chapter [0.9](part-00-orientation/09-your-workstation.md) helps), and then, for example:

```bash
git clone https://github.com/omerekmen/zero-to-frontier-software-data-and-ai
cd zero-to-frontier-software-data-and-ai/part-12-classical-machine-learning/01-linear-regression/code

uv run --no-project --python 3.15 --with numpy,scikit-learn python python/linear_regression.py

cd linreg-rs
cargo run --release
```

Each program stands next to its saved output (`.out`), so you can compare. Times will differ on your computer.

## Good to know

- [SECURITY.md](SECURITY.md): how the packages from other people are chosen and checked.
- [DATA.md](DATA.md): where the data come from, and their licences.
- [CONTRIBUTING.md](CONTRIBUTING.md): questions, mistakes and ideas are welcome.

## Licence

© 2026 Ömer Ekmen

- **Text and pictures:** [CC BY-NC-SA 4.0](LICENSE). You may share and adapt them if you name the author, link to this repository, do not earn money with them, and give your version the same licence.
- **Code:** [MIT](LICENSE-CODE), in the folders `code` and in the listings of the chapters. You may use it anywhere, also at work, if you keep the notice.
- **Data of other people** keep their own licences, see [DATA.md](DATA.md).

To name the source: *From Zero to Frontier: Software, Data and AI* by Ömer Ekmen, github.com/omerekmen/zero-to-frontier-software-data-and-ai, CC BY-NC-SA 4.0.
