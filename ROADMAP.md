# From Zero to Frontier: Software, Data and AI — Master Roadmap

[Contents](README.md)

This is the blueprint for a complete, open guide to software, data and AI engineering, from absolute zero to research level. Every chapter is layered, so an intern, a senior engineer and an architect can each read it to the depth they need. One running system, Rides, a ride-hailing platform, ties the parts together: the software parts build it, the data parts move and model its data, and the AI parts learn from it.

## Who this series is for

The series assumes no prior knowledge: the math starts at school level, the software parts start at "what is an application", and every term is defined the first time it appears. From there it climbs to the depth that senior engineers, architects and researchers need.

- Newcomers: students, interns, career changers and curious professionals.
- Software engineers: back-end (Rust first, with Python, C# and Java compared), front-end and full-stack, at every grade.
- Data people: data engineers, analytics engineers, analysts and data scientists.
- ML and AI engineers, including LLM application, MLOps and inference engineers.
- Infrastructure engineers: DevOps, SRE and platform engineers.
- Architects and staff engineers who design whole systems, from services to data and AI platforms.
- Researchers and principal engineers who want full derivations, proofs and open problems.
- Leaders: engineering managers, product managers and executives who need to judge technical work and make decisions about it.

Forward deployed engineers and developer advocates get their own reading paths, built from the tracks above.

## Reader levels

Every layer of every chapter is tagged with one of six levels. Levels are cumulative: an L3 reader reads the L1, L2 and L3 layers and can stop there.

| Level | Typical reader | What they take from each chapter |
| --- | --- | --- |
| L1 Newcomer | Students, interns, curious readers, non-technical leaders | The idea in plain words, pictures and analogies, and why it matters |
| L2 Junior | Junior engineers, analysts and data scientists | Definitions, a worked example, working code, correct use of the standard tools |
| L3 Mid-level | Engineers who own a service, a pipeline or a model end to end | How it works inside, tuning, debugging, choosing between methods |
| L4 Senior | Senior engineers who lead projects | The theory behind the behavior, scaling, production failure modes, performance |
| L5 Staff / Architect | Staff engineers, architects, tech leads | System design, trade-offs, cost, reliability, platform and build-vs-buy decisions |
| L6 Principal / Researcher | Researchers and principal engineers | Rigorous theory, recent papers, open problems and research directions |

## The series at a glance

![Four foundations, then three tracks that meet in MLOps and architecture. The series at a glance · 22 parts and the appendices](images/roadmap-1-four-foundations-then-three-tracks-that.png)

*The series at a glance · 22 parts and the appendices*

Part 0 comes first. The four foundations (I, II, III and IV) can then be read in any order or side by side. Three tracks follow, software (V to IX), data (X and XI), and AI and ML (XII to XVII), and meet in MLOps (XVIII) and architecture (XIX). Part XX gathers the research layers of every track, Part XXI the careers around the code, and the appendices serve every part.

## The running system: Rides

Rides is a ride-hailing platform in five cities, built across the series. Parts II and III analyse a million generated rides; the software parts build the platform that produces them, and simulated riders and drivers call its real API, so readers watch the same data being born, moved and used.

| Stage | What gets built | Parts | Main tools |
| --- | --- | --- | --- |
| Apps and API | Rider and driver web apps, and simulators that act as thousands of users, calling a public API through a gateway | IV, VI, VII | Rust (axum, tonic), Nginx, React, Svelte |
| Services and databases | Accounts, trips, pricing, matching and simulated payments, each owning its tables; caches and live driver locations | VI | PostgreSQL, Redis, sqlx |
| Events | A transactional outbox publishes trip events to a log; consumers send receipts and update read models | VI, VIII | Kafka |
| Scale and failure | Several instances behind a load balancer, read replicas, sharded trips, failover and chaos drills | VIII | A load balancer and Raft built in Rust, then standard tools |
| Operations | Containers, CI/CD, tracing across every service, SLOs and incident drills | IX | Docker, Kubernetes on kind, OpenTofu, OpenTelemetry, Prometheus |
| Data platform | Change data capture into lakehouse tables, orchestrated loads, a star schema in dbt, streaming surge metrics | X, XI | PostgreSQL logical replication, Iceberg, Airflow, dbt, DuckDB, ClickHouse, Spark, Flink |
| Analytics and ML | Dashboards and A/B tests, then ETA, demand and fraud models on point-in-time features | III, XII, XVIII | Python, Polars, scikit-learn, PyTorch |
| Back to the product | Models behind a Rust inference service; an LLM assistant that answers riders from their trip history | XVII, XVIII | Rust, model APIs, MCP |

Two loops close the system: streaming surge prices go back to the pricing service, and trained models return as predictions the services call. The generator of Parts II and III, `make_rides.py`, stays as it is; the simulator is tuned to produce rides with the same distributions, so the two can be compared.

## Reading paths by role

No reader needs to read everything cover to cover. Each role starts in a different place, reads a core set of parts to its level, and goes deep where its job demands.

| Role | Start with | Core reading | Go deep on |
| --- | --- | --- | --- |
| Newcomer, student, intern | 0, including 0.10 | Parts I to IV at L1–L2, then XII and XIII at L1–L2 | The L1 layers of Parts XVI and XVII, to see where it all leads |
| Software engineer | 0, IV | 2.1, 2.2, 2.7, then V and VI at L2–L3 | VII, VIII, IX |
| Front-end engineer | 0, IV | VII at L2–L3; 5.10, 6.9 | 7.9 to 7.11, 7.14, 8.3 |
| Full-stack engineer | 0, IV | V, VI and VII at L2–L3; 9.4, 9.8 | 6.17, 7.9, IX |
| Backend engineer (Rust) | IV, 2.7 | V, VI and VIII at L3–L4 | 6.2 async Rust, 8.6 to 8.9, IX |
| Data engineer | 0, III | X and XI at L3; 4.4 and 4.6 | 6.5 databases, 8.4 to 8.6, 11.3 to 11.5, 19.3 |
| Analytics engineer | III | 10.3, 10.4, 10.8 and 10.11 at L3 | [12.16 causal inference and A/B tests](part-12-classical-machine-learning/16-causal-inference/README.md), 10.12 |
| AI and data scientist | 0, III | I, III and XII at L2–L3; 4.11; 10.3, 10.4 | [12.13 time series](part-12-classical-machine-learning/13-time-series/README.md), 12.16 A/B tests with CUPED, XIII and XIV |
| ML engineer | 0, II | III, XII, XIII, XIV and XVIII at L3; 6.1 to 6.4; 9.4, 9.8 | 16.10, 18.4 to 18.9, XI |
| DevOps, SRE, platform engineer | IV | IX at L3–L4, 8.11 | VIII, 18.5 to 18.9 |
| MLOps engineer | XVIII | XVIII, IX and XI at L3–L4 | 18.11, 19.3, 19.7 |
| AI engineer | 0, XVII | 6.1 to 6.4, 16.6 to 16.14, XVII at L3 | 17.11 to 17.13, 18.11, 19.4, 19.5 |
| Inference engineer | 13.10, 16.14 | 18.8, 18.11, 8.2 and 9.5 at L4 | 14.10, 16.10, 19.7 |
| Forward deployed engineer | 0.10, 21.4 | VI, VII, XVII, 9.4 to 9.8, 4.11 and 4.12 at L3 | 21.2, 21.8, 8.13 |
| Software architect | 5.9, 21.6 | V, VIII, IX and XIX at L4–L5 | 5.11, 8.12 to 8.14, 11.8 |
| Developer relations | 21.5 | One technical track at L2–L3 | 21.2, [5.10 API design](part-05-software-design-and-construction/10-api-design.md) |
| Researcher, principal engineer | Part I at L6 | Parts XII to XVI at L6 | Research (XX) and every frontier layer |
| Manager, product lead, executive | 0, including 0.10 | The L1 layers of every part | Strategy, governance and cost (XIX), 21.7, 21.8 |

### Ladders by level

Each track has a ladder: what to read at each level, and what a reader can do after it.

#### Software and backend engineering

| Level | Read | Can do after |
| --- | --- | --- |
| L1 Intern | 0.10; 4.1, 4.4, 4.6 to 4.8 and 4.10 at L1; 2.1, 2.7 | Explain how a request reaches a server and comes back; run the Rides services locally |
| L2 Junior | IV and V at L2; 6.1, 6.3 to 6.10 and 6.13 at L2 | Build and test a service with an API, auth, migrations and logs |
| L3 Mid-level | VI at L3; 8.1 to 8.5 and 8.11; 9.4, 9.8, 9.9 | Own a service in production: async code, caching, messaging, the outbox, observability |
| L4 Senior | VI and VIII at L4; 9.5, 9.10 | Lead a system through growth and incidents; set SLOs; review designs |
| L5 Staff | 5.7 to 5.11 and 8.9 to 8.14 at L5; XIX; 21.6 | Design systems that span teams and record the decisions |
| L6 Principal | 8.6 to 8.8 at L6; 20.7 | Reason about the correctness of distributed protocols; follow research |

#### Front-end engineering

| Level | Read | Can do after |
| --- | --- | --- |
| L1 Intern | 0.10; 4.1, 4.8; 7.1 to 7.3 at L1 | Build an accessible static page and explain how the browser shows it |
| L2 Junior | 7.2 to 7.6 and 7.12 at L2; 5.10 | Build and test a React app in TypeScript that calls the Rides API |
| L3 Mid-level | VII at L3; 6.9, 6.13 | Own a production app: state, rendering choice, performance and security |
| L4 Senior | 7.7 to 7.11 and 7.13 at L4; 8.3 | Lead rendering and performance decisions across several apps |
| L5 Staff | 7.14; 5.9, 5.11; 21.6 | Design a design system and a front-end architecture for many teams |
| L6 Principal | The frontier layers of VII; 20.7 | Follow research on rendering, WebAssembly and the web platform |

#### Data engineering

| Level | Read | Can do after |
| --- | --- | --- |
| L1 Intern | 0.10; 3.1, 3.2; 10.1, 10.2; 4.4 | Explain where data comes from and how it reaches a dashboard |
| L2 Junior | 3.2 to 3.4; 10.3 to 10.8 and 10.11 at L2; 4.6 | Build an orchestrated, tested batch pipeline with dbt models |
| L3 Mid-level | X at L3; 3.8; 6.5, 6.12; 11.1 to 11.4 | Run CDC ingestion, a lakehouse and Spark jobs; own data quality |
| L4 Senior | XI at L4; 8.4 to 8.6, 8.10; 9.5, 9.9 | Run stateful streaming pipelines; tune cost and performance |
| L5 Staff | 11.8, 10.12, 19.3, 21.6 | Design the data platform; set contracts and governance across teams |
| L6 Principal | 11.5 and 11.7 at L6; 8.6 to 8.8 | Work on engine internals and follow research on query and stream processing |

#### Infrastructure, DevOps and SRE

| Level | Read | Can do after |
| --- | --- | --- |
| L1 Intern | 0.10; 4.1 to 4.4 and 4.6 to 4.10 at L1; 9.1 | Explain what production is and how code reaches it |
| L2 Junior | IV at L2; 9.2 to 9.4, 9.8 and 9.9 at L2 | Run Linux servers, build containers, keep a CI pipeline green |
| L3 Mid-level | IX at L3; 6.14, 6.16; 8.2, 8.11 | Run Kubernetes and infrastructure as code; build dashboards and alerts |
| L4 Senior | IX and VIII at L4; 18.5 to 18.9 for ML platforms | Lead incident response, SLOs and capacity planning |
| L5 Staff | 9.12, 19.7, 19.8, 21.6 | Design the internal platform and its cost model |
| L6 Principal | 9.10 at L6; 8.6 to 8.8; 20.7 | Analyse large-scale failures; follow reliability research |

## How every chapter is written

Every chapter uses the same layered template, ordered from gentle to deep. Each layer heading carries its level tag (for example "\[L3\] Derivations"), so readers can scan for their depth and stop when they have what they need. Chapters skip layers that do not apply.

| # | Layer | Level | What it contains |
| --- | --- | --- | --- |
| 1 | Level map | All | Prerequisites with links, and what each level should take from the chapter |
| 2 | The big idea | L1 | Plain-language explanation, analogies, a picture, why it matters, real-world uses |
| 3 | Formal setup | L2 | Definitions, notation and assumptions |
| 4 | Worked example by hand | L2 | Small numbers, every step shown |
| 5 | Python (Code) | L2 | From scratch in NumPy, then the standard library (scikit-learn or PyTorch). In engineering chapters: Rust first, TypeScript in Part VII, Python where the tool is Python |
| 6 | Derivations (How it works inside) | L3 | Full step-by-step math, with recap boxes for prerequisites. In engineering chapters: the internals, step by step |
| 7 | In practice | L3 | Hyperparameters, tuning, debugging, common mistakes, when to choose this method |
| 8 | Rust | L3–L4 | An idiomatic Rust implementation, with performance notes and benchmarks against Python |
| 9 | Theory and proofs (Guarantees and limits) | L4 | Theorems, proofs, guarantees, and where they stop holding. In engineering chapters: consistency arguments, complexity bounds, failure models |
| 10 | At scale and in production | L4 | Numerical issues, memory, latency, failure modes, monitoring |
| 11 | Architecture and trade-offs | L5 | Where it fits in a larger system, alternatives, cost, build vs buy |
| 12 | Frontier | L6 | Recent research, open problems, key papers |
| 13 | Summary | All | Key results, glossary, notation table, one-page cheat sheet |
| 14 | Exercises | L1–L6 | Graded by level: concept checks, derivations, coding, proofs, design problems, research questions |
| 15 | Interview questions | L2–L5 | Typical questions at each level, with model answers |
| 16 | Further reading | All | Books, papers and courses, each tagged with its level |

Engineering chapters (Parts IV to XI) use the names in brackets for layers 5, 6 and 9; the layers keep their place. Six chapters of Part VI (6.3, 6.4, 6.6, 6.9, 6.11 and 6.15) add an Other stacks layer with the same code in Python (FastAPI), C# (ASP.NET Core) and Java (Spring Boot), each with its tests.

## Part 0: Orientation

Part 0 gives every reader the same mental map before any math or code, and every reading path starts here. It ends with 0.10, which follows one ride through the whole Rides platform.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 0.1 | [How to use this series](part-00-orientation/01-how-to-use-this-series.md) | Levels, reading paths, conventions, how to get help | L1 |
| 0.2 | [What AI is](part-00-orientation/02-what-ai-is.md) | Definitions, narrow vs general AI, what "learning" means for a machine | L1–L2 |
| 0.3 | [A history of AI](part-00-orientation/03-a-history-of-ai.md) | Symbolic AI, expert systems, AI winters, statistical ML, deep learning, foundation models | L1–L3 |
| 0.4 | [The map of the field](part-00-orientation/04-the-map-of-the-field.md) | How AI, ML, deep learning and data science relate. Supervised, unsupervised, self-supervised and reinforcement learning | L1–L2 |
| 0.5 | [The ML recipe](part-00-orientation/05-the-ml-recipe.md) | The five parts of every method: data, model, loss, optimization, evaluation | L1–L3 |
| 0.6 | [Learning as function approximation](part-00-orientation/06-learning-as-function-approximation.md) | Hypothesis spaces, generalization, overfitting, the no-free-lunch theorem | L2–L4 |
| 0.7 | [The AI landscape today](part-00-orientation/07-the-ai-landscape-today.md) | Model families, open vs closed models, compute, the industry stack. Revised as the field moves | L1–L5 |
| 0.8 | [Roles and careers](part-00-orientation/08-roles-and-careers.md) | The roles across software, data and AI, what each does, the skills expected at each level, how to grow; Part XXI goes deeper | L1–L5 |
| 0.9 | [Your workstation](part-00-orientation/09-your-workstation.md) | Python (uv, Jupyter), Rust (rustup, cargo), Node.js, Git, Docker, PostgreSQL and Redis, cloud GPUs | L1–L2 |
| 0.10 | [From app to model: the whole stack](part-00-orientation/10-from-app-to-model.md) | A guided tour of Rides: app, services, events, data platform, analytics, models and operations, and which part teaches each | L1–L2 |

## Part I: Mathematical foundations

Part I starts at school math and climbs to the tools researchers use. Newcomers read the L1–L2 layers slowly; readers with a math background skim to the ML-specific depth in the L3+ layers.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 1.1 | [Math warm-up](part-01-mathematical-foundations/01-math-warm-up.md) | Numbers, sets, functions, graphs, summation notation, how to read a formula | L1 |
| 1.2 | [Vectors and matrices](part-01-mathematical-foundations/02-vectors-and-matrices.md) | Vectors, dot products, matrix multiplication, seen as geometry and as data | L1–L3 |
| 1.3 | [Linear algebra in depth](part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | Vector spaces, rank, projections, eigendecomposition, SVD, positive definite matrices, factorizations | L2–L6 |
| 1.4 | [Calculus](part-01-mathematical-foundations/04-calculus.md) | Limits, derivatives, integrals, Taylor series, partial derivatives | L1–L3 |
| 1.5 | [Matrix calculus](part-01-mathematical-foundations/05-matrix-calculus.md) | Gradients, Jacobians, Hessians, the vector chain rule, the identities behind backpropagation | L3–L5 |
| 1.6 | [Automatic differentiation](part-01-mathematical-foundations/06-automatic-differentiation.md) | Forward and reverse mode, computational graphs, how frameworks compute gradients | L2–L5 |
| 1.7 | [Probability](part-01-mathematical-foundations/07-probability.md) | Random variables, distributions, expectation, Bayes' rule, the multivariate Gaussian, concentration inequalities, measure-theoretic foundations | L1–L6 |
| 1.8 | [Statistics and inference](part-01-mathematical-foundations/08-statistics-and-inference.md) | Estimators, bias and variance, maximum likelihood, MAP, Bayesian inference, hypothesis tests, bootstrap | L1–L5 |
| 1.9 | [Optimization](part-01-mathematical-foundations/09-optimization.md) | Convexity, gradient descent and its convergence, SGD, momentum, Adam, constrained optimization, KKT, duality | L2–L6 |
| 1.10 | [Information theory](part-01-mathematical-foundations/10-information-theory.md) | Entropy, cross-entropy, KL divergence, mutual information, and why they become loss functions | L2–L5 |
| 1.11 | [High-dimensional geometry](part-01-mathematical-foundations/11-high-dimensional-geometry.md) | The curse of dimensionality, concentration of measure, random projections | L3–L6 |
| 1.12 | [Numerical computing](part-01-mathematical-foundations/12-numerical-computing.md) | Floating point, rounding, conditioning, numerical stability, mixed precision | L2–L5 |

## Part II: Programming and tools (Python and Rust)

Part II teaches the two languages used throughout the series: Python for experimenting, Rust for fast and safe production code. It starts from "what is a program" for readers who have never coded.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 2.1 | [Programming from zero](part-02-programming-and-tools/01-programming-from-zero.md) | What a program is, variables, control flow, functions, in Python | L1 |
| 2.2 | [Python for ML](part-02-programming-and-tools/02-python-for-ml.md) | Data structures, classes, typing, environments, notebooks, packaging | L1–L3 |
| 2.3 | [NumPy and vectorization](part-02-programming-and-tools/03-numpy-and-vectorization.md) | Arrays, broadcasting, memory layout, why Python loops are slow | L2–L4 |
| 2.4 | [Tabular data tools](part-02-programming-and-tools/04-tabular-data-tools.md) | pandas and Polars: loading, reshaping, joining, aggregating | L2–L3 |
| 2.5 | [Visualization](part-02-programming-and-tools/05-visualization.md) | Matplotlib and the principles of a clear chart | L1–L3 |
| 2.6 | [PyTorch](part-02-programming-and-tools/06-pytorch.md) | Tensors, devices, autograd, modules, data loaders, compilation | L2–L4 |
| 2.7 | [Rust from zero](part-02-programming-and-tools/07-rust-from-zero.md) | Ownership, borrowing, lifetimes, traits, generics, error handling, cargo | L2–L4 |
| 2.8 | [Numerical Rust](part-02-programming-and-tools/08-numerical-rust.md) | ndarray and nalgebra, iterators, rayon parallelism, SIMD, benchmarking with criterion | L3–L5 |
| 2.9 | [The Rust ML ecosystem](part-02-programming-and-tools/09-the-rust-ml-ecosystem.md) | [linfa](https://github.com/rust-ml/linfa) for classical ML, [Burn](https://docs.rs/crate/burn/latest) for training and inference, [Candle](https://github.com/huggingface/candle) for lightweight inference, Polars, tokenizers | L3–L5 |
| 2.10 | [Python and Rust together](part-02-programming-and-tools/10-python-and-rust-together.md) | PyO3 and maturin, zero-copy data sharing with Apache Arrow | L3–L5 |
| 2.11 | [Software engineering for ML](part-02-programming-and-tools/11-software-engineering-for-ml.md) | Git, testing ML code, reproducibility, project structure, code review | L2–L5 |

## Part III: Data

Part III covers the work that takes most of a real project's time, from a single CSV file up to company-scale data platforms.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 3.1 | [What data is](part-03-data/01-what-data-is.md) | Tabular, text, image, audio, time series and graph data; structured vs unstructured | L1–L2 |
| 3.2 | [Getting and storing data](part-03-data/02-getting-and-storing-data.md) | Files (CSV, Parquet), SQL from basics to window functions, APIs | L1–L3 |
| 3.3 | [Cleaning data](part-03-data/03-cleaning-data.md) | Missing values, outliers, duplicates, inconsistent labels | L2–L3 |
| 3.4 | [Exploratory data analysis](part-03-data/04-exploratory-data-analysis.md) | Summary statistics, distributions, correlations, visual exploration | L1–L3 |
| 3.5 | [Feature engineering](part-03-data/05-feature-engineering.md) | Scaling, encoding, text and date features, feature selection | L2–L4 |
| 3.6 | [Splitting and validation](part-03-data/06-splitting-and-validation.md) | Train, validation and test sets, cross-validation, time-based splits, data leakage | L2–L4 |
| 3.7 | [Labeling and annotation](part-03-data/07-labeling-and-annotation.md) | Labeling workflows, label quality, weak supervision, synthetic data | L2–L5 |
| 3.8 | [Data at scale](part-03-data/08-data-at-scale.md) | Pipelines, warehouses and lakehouses, batch vs streaming, data quality checks: the ML practitioner's view, which Parts X and XI take further | L3–L5 |
| 3.9 | [Data responsibility](part-03-data/09-data-responsibility.md) | Sampling bias, privacy, anonymization, licensing and consent | L1–L5 |

## Part IV: How software works

Part IV is the fourth foundation, read beside Parts I, II and III. It goes from "what is an application" to a server written by hand: what every software, data and AI engineer should know about the machine and the network.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 4.1 | [What an application is](part-04-how-software-works/01-what-an-application-is.md) | Programs and apps, clients and servers, front end and back end; one ride request followed from phone to database and back | L1–L2 |
| 4.2 | [How a computer runs a program](part-04-how-software-works/02-how-a-computer-runs-a-program.md) | CPU and instructions, the memory hierarchy, compilers and interpreters, the stack and the heap | L1–L4 |
| 4.3 | [Operating systems](part-04-how-software-works/03-operating-systems.md) | Processes and threads, scheduling, virtual memory, system calls, file systems, I/O | L2–L5 |
| 4.4 | [Linux and the shell](part-04-how-software-works/04-linux-and-the-shell.md) | Files and permissions, processes and signals, pipes, package managers, shell scripts, SSH | L1–L3 |
| 4.5 | [Concurrency](part-04-how-software-works/05-concurrency.md) | Threads, locks and atomics, race conditions and deadlocks, event loops and async I/O, in Python and Rust | L2–L5 |
| 4.6 | [Networks](part-04-how-software-works/06-networks.md) | Packets, IP addresses and subnets, TCP and UDP, ports and sockets, the OSI and TCP/IP models | L1–L4 |
| 4.7 | [DNS, domains and hosting](part-04-how-software-works/07-dns-domains-and-hosting.md) | Domain names, resolution and records, registrars, data centers, what hosting means | L1–L3 |
| 4.8 | [HTTP and the web](part-04-how-software-works/08-http-and-the-web.md) | Requests and responses, methods, status codes, headers, cookies, HTTP/1.1 to HTTP/3, how a browser loads a page | L1–L4 |
| 4.9 | [Cryptography and HTTPS](part-04-how-software-works/09-cryptography-and-https.md) | Hashing, symmetric and public-key encryption, signatures, certificates, the TLS handshake | L2–L5 |
| 4.10 | [What a server is](part-04-how-software-works/10-what-a-server-is.md) | Web and application servers, reverse proxies such as Nginx, serving many users at once; a TCP and HTTP server in Rust | L1–L4 |
| 4.11 | [Data structures and algorithms](part-04-how-software-works/11-data-structures-and-algorithms.md) | Big-O, arrays, hash maps, trees, heaps, graphs, sorting and searching, in Python and Rust | L1–L5 |
| 4.12 | [Algorithmic problem solving](part-04-how-software-works/12-algorithmic-problem-solving.md) | Recursion, divide and conquer, dynamic programming, graph algorithms, the coding interview | L2–L5 |

## Part V: Software design and construction

Part V is about writing code that a team can change for years, from clean functions to the choice between a monolith and microservices.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 5.1 | [Programming paradigms](part-05-software-design-and-construction/01-programming-paradigms.md) | Procedural, object-oriented and functional programming, and how Python and Rust support each | L1–L3 |
| 5.2 | [Clean code](part-05-software-design-and-construction/02-clean-code.md) | Naming, small functions, cohesion, comments, error handling, style and linters | L1–L3 |
| 5.3 | [Design principles](part-05-software-design-and-construction/03-design-principles.md) | SOLID, DRY, YAGNI, coupling and cohesion, composition over inheritance, the Law of Demeter | L2–L4 |
| 5.4 | [Design patterns](part-05-software-design-and-construction/04-design-patterns.md) | Creational, structural and behavioral patterns (GoF), in Python and idiomatic Rust with traits, enums and builders | L2–L5 |
| 5.5 | [Testing software](part-05-software-design-and-construction/05-testing-software.md) | Unit, integration and end-to-end tests, TDD, test doubles, property-based, contract and mutation testing | L2–L5 |
| 5.6 | [Refactoring and legacy code](part-05-software-design-and-construction/06-refactoring-and-legacy-code.md) | Code smells, safe refactoring steps, working with code you did not write | L2–L4 |
| 5.7 | [Domain-driven design](part-05-software-design-and-construction/07-domain-driven-design.md) | Ubiquitous language, entities, value objects, aggregates, repositories, bounded contexts, context maps | L3–L5 |
| 5.8 | [Application architecture](part-05-software-design-and-construction/08-application-architecture.md) | Layered, hexagonal and clean architecture, MVC, dependency injection, CQRS inside one service | L3–L5 |
| 5.9 | [Architectural styles](part-05-software-design-and-construction/09-architectural-styles.md) | Monolith, modular monolith, service-oriented, microservices, event-driven, serverless, microkernel; when each fits | L3–L5 |
| 5.10 | [API design](part-05-software-design-and-construction/10-api-design.md) | Resource modelling, REST, gRPC and GraphQL, versioning, pagination, errors as problem details (RFC 9457), idempotency keys, OpenAPI | L2–L5 |
| 5.11 | [Documenting and deciding](part-05-software-design-and-construction/11-documenting-and-deciding.md) | Requirements, C4 diagrams, architecture decision records, design docs and reviews | L2–L5 |
| 5.12 | [Working as a software team](part-05-software-design-and-construction/12-working-as-a-software-team.md) | Branching workflows, code review, agile and Kanban, estimation, technical debt | L1–L4 |
| 5.13 | [AI-assisted software development](part-05-software-design-and-construction/13-ai-assisted-software-development.md) | Coding agents such as Claude Code, context files, skills and hooks, reviewing generated code, where agents fail | L1–L5 |

## Part VI: Backend engineering with Rust

Part VI builds the services of Rides in Rust, from a raw socket to a tested, observable backend. Chapters 6.3, 6.4, 6.6, 6.9, 6.11 and 6.15 add an Other stacks layer with the same code in Python (FastAPI), C# (ASP.NET Core) and Java (Spring Boot), each with its tests, and 6.17 compares all four.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 6.1 | [The backend engineer's job](part-06-backend-engineering-with-rust/01-the-backend-engineers-job.md) | What runs behind an app, the life of a request, the Rides backend, a cargo workspace for services | L1–L3 |
| 6.2 | [Async Rust](part-06-backend-engineering-with-rust/02-async-rust.md) | Futures, async and await, the tokio runtime, tasks, channels, cancellation, pinning | L3–L5 |
| 6.3 | [An HTTP service from scratch](part-06-backend-engineering-with-rust/03-http-service-from-scratch.md) | HTTP parsed on a TCP socket, then hyper, then axum and actix-web side by side: routing, extractors, middleware with tower, and which of the two to choose | L2–L4 |
| 6.4 | [REST and gRPC APIs in Rust](part-06-backend-engineering-with-rust/04-rest-and-grpc-apis-in-rust.md) | Handlers, validation, error types, generated OpenAPI, tonic for gRPC, streaming responses | L2–L4 |
| 6.5 | [Relational databases in depth](part-06-backend-engineering-with-rust/05-relational-databases-in-depth.md) | The relational model, normalization, B-tree indexes, query plans, transactions, isolation levels, locks and MVCC in PostgreSQL | L2–L5 |
| 6.6 | [Data access in Rust](part-06-backend-engineering-with-rust/06-data-access-in-rust.md) | sqlx, connection pools, migrations, the N+1 problem, ORMs (Diesel, SeaORM) against plain SQL | L2–L4 |
| 6.7 | [Beyond relational](part-06-backend-engineering-with-rust/07-beyond-relational.md) | Key-value, document, wide-column, search, time-series and graph stores; how to choose | L2–L5 |
| 6.8 | [Caching](part-06-backend-engineering-with-rust/08-caching.md) | Cache-aside, write-through and write-behind, expiry and invalidation, stampedes, Redis from Rust | L2–L5 |
| 6.9 | [Authentication and authorization](part-06-backend-engineering-with-rust/09-authentication-and-authorization.md) | Passwords (Argon2, bcrypt), two-factor codes, fingerprints and faces, passkeys, sessions and cookies, JWT, OAuth 2.0 and OpenID Connect, RBAC and ABAC, account recovery | L2–L5 |
| 6.10 | Web and API security | OWASP Top 10, input validation, CORS and CSP, rate limiting, secrets, dependency audits | L2–L5 |
| 6.11 | Asynchronous work and messaging | Background jobs, queues against logs, RabbitMQ and Kafka, consumer groups, delivery guarantees | L3–L5 |
| 6.12 | Reliable events | Idempotency, the transactional outbox and inbox, change data capture, event schemas and versioning | L3–L5 |
| 6.13 | Real-time features | WebSockets, server-sent events, long polling; live driver locations | L2–L4 |
| 6.14 | Observability for services | Structured logs, metrics, distributed tracing with tracing and OpenTelemetry, health checks | L2–L5 |
| 6.15 | Testing and performance of services | Integration tests against real databases, contract tests, load tests, flame graphs, benchmarks | L3–L5 |
| 6.16 | Configuration, packaging and deployment | Twelve-factor apps, configuration and secrets, graceful shutdown, small container images for Rust | L2–L4 |
| 6.17 | Backend stacks compared | One Rides service in Rust, Python (FastAPI), C# (ASP.NET Core) and Java (Spring Boot): code, tests (pytest, xUnit, JUnit), throughput, latency, memory, start-up time, image size | L3–L5 |
| 6.18 | Capstone: the Rides backend | Accounts, trips, pricing, matching and payments working end to end, driven by the simulator | L3–L5 |

## Part VII: Front-end engineering

Part VII covers the apps people touch: how a browser works, then React and Svelte with TypeScript, Rust in the browser, and the Rides apps on the Rust backend.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 7.1 | How the browser works | Parsing HTML and CSS, the DOM, layout and paint, the JavaScript event loop, browser storage | L1–L4 |
| 7.2 | HTML and accessibility | Semantic HTML, forms and validation, ARIA, keyboard use, WCAG | L1–L3 |
| 7.3 | CSS and layout | The box model, flexbox and grid, responsive design, design tokens, CSS architecture | L1–L3 |
| 7.4 | JavaScript and TypeScript | The language, modules, promises and async, TypeScript types and generics, tooling (Node, Vite, linters) | L1–L4 |
| 7.5 | Talking to the backend | fetch, REST and GraphQL clients, types generated from OpenAPI, auth and tokens in the browser, CORS, WebSockets | L2–L4 |
| 7.6 | React | Components, props and state, hooks and effects, forms and lists; the Rides rider app | L2–L4 |
| 7.7 | State and data in React apps | Client state against server state, caching and refetching, routing, loading and error states | L2–L5 |
| 7.8 | Svelte and SvelteKit | Compiled reactivity, SvelteKit routing, loaders and form actions; the driver app, compared with React | L2–L4 |
| 7.9 | Rendering strategies | Single-page apps, server-side rendering, static generation, streaming and hydration; where each fits | L3–L5 |
| 7.10 | Rust and WebAssembly in the browser | WebAssembly, wasm-bindgen, Leptos; sharing Rust code between server and browser; when it pays off | L3–L5 |
| 7.11 | Web performance | Core Web Vitals, bundles and code splitting, images, caching, measuring with Lighthouse | L3–L5 |
| 7.12 | Testing front ends | Unit and component tests with Vitest, end-to-end tests with Playwright, visual and accessibility checks | L2–L4 |
| 7.13 | Front-end security | XSS, CSRF, Content Security Policy, where tokens live, dependency risks | L3–L5 |
| 7.14 | Design systems and front-end architecture | Component libraries, design tokens, monorepos, micro-frontends; PWAs and desktop apps with Tauri | L4–L5 |
| 7.15 | Capstone: the Rides apps | Rider app, driver app and operations dashboard on the Rust backend, tested end to end | L3–L5 |

## Part VIII: Distributed systems and system design

Part VIII explains what changes when one machine is not enough, and gives a repeatable method for designing systems that keep working.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 8.1 | Why systems become distributed | Limits of one machine, latency numbers, scaling up against scaling out, the fallacies of distributed computing | L1–L4 |
| 8.2 | Load balancing | Layer 4 and layer 7, algorithms, health checks, consistent hashing; a load balancer in Rust | L2–L5 |
| 8.3 | Caching and content delivery at scale | Cache layers, push and pull CDNs, cache consistency, hot keys | L2–L5 |
| 8.4 | Replication | Leader-follower, multi-leader and leaderless replication, replication lag, failover | L3–L5 |
| 8.5 | Partitioning and sharding | Range and hash partitioning, rebalancing, secondary indexes, hot spots | L3–L5 |
| 8.6 | Consistency models | Linearizable, sequential, causal and eventual consistency; CAP and PACELC; quorums | L3–L6 |
| 8.7 | Time and order | Clock skew, Lamport and vector clocks, hybrid logical clocks | L4–L6 |
| 8.8 | Consensus | Leader election, Raft built in Rust, Paxos, what etcd and ZooKeeper provide | L4–L6 |
| 8.9 | Distributed transactions | Two-phase commit, orchestrated and choreographed sagas, the outbox across services, compensations | L3–L5 |
| 8.10 | Event-driven systems | The log as backbone, event sourcing, CQRS across services, what exactly-once really means | L3–L5 |
| 8.11 | Resilience patterns | Timeouts, retries with backoff and jitter, circuit breakers, bulkheads, rate limiting, backpressure, load shedding | L2–L5 |
| 8.12 | Cloud design patterns | Gateway, backends for frontends, sidecar, strangler fig, anti-corruption layer, claim check; performance antipatterns | L3–L5 |
| 8.13 | The system design method | Requirements, estimates, APIs, data model, high-level design, deep dives, trade-offs; the interview format | L2–L5 |
| 8.14 | System design case studies | URL shortener, rate limiter, chat, news feed, autocomplete, ride matching, payments | L3–L6 |

## Part IX: Infrastructure, DevOps and SRE

Part IX shows how services get to production and stay healthy there, from one Linux box to a cluster with SLOs.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 9.1 | From one server to a fleet | What DevOps, SRE and platform engineering are; environments; the path from laptop to production | L1–L3 |
| 9.2 | Running Linux servers | systemd services, users and permissions, logs, disks and memory, hardening | L2–L4 |
| 9.3 | Networking for operators | Subnets and CIDR, firewalls, NAT, VPNs, forward and reverse proxies, TLS termination | L2–L4 |
| 9.4 | Containers | Images and layers, namespaces and cgroups, Dockerfiles, registries, containers against virtual machines | L2–L4 |
| 9.5 | Kubernetes | Pods, deployments, services, ingress, configuration and secrets, autoscaling, operators | L3–L5 |
| 9.6 | Infrastructure as code | Terraform and OpenTofu, state, modules, configuration management with Ansible, GitOps with Argo CD | L3–L5 |
| 9.7 | Cloud platforms | Compute, storage, databases, networking and identity on AWS, Google Cloud and Azure side by side; serverless | L2–L5 |
| 9.8 | CI/CD and release engineering | Pipelines, artifacts, blue-green and canary releases, feature flags, rollbacks | L2–L5 |
| 9.9 | Monitoring and observability | Prometheus metrics, Grafana dashboards, logs, traces, alerts people trust | L2–L5 |
| 9.10 | Site reliability engineering | SLIs, SLOs and error budgets, incident response, postmortems, on-call, capacity planning, chaos testing | L3–L6 |
| 9.11 | Security in operations | Secrets management, identity and least privilege, supply-chain security (SBOMs, signing), policy as code | L3–L5 |
| 9.12 | Cost and platform engineering | FinOps, right-sizing, internal developer platforms, golden paths | L4–L5 |

## Part X: Data engineering

Part X turns application data into reliable analytical data: where it is born, how it moves, and how it is modelled and served.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 10.1 | The data engineer's job | The data engineering lifecycle; the role beside analysts, scientists and ML engineers; where Rides data comes from | L1–L3 |
| 10.2 | Where data is born | OLTP databases, application events, logs, third-party APIs, files, devices; collection trade-offs | L1–L3 |
| 10.3 | Data modelling | Normalized and dimensional models, star and snowflake schemas, slowly changing dimensions, Data Vault, wide tables | L2–L5 |
| 10.4 | Advanced SQL for engineers | Window functions in depth, incremental queries, query plans, tuning in a warehouse | L2–L5 |
| 10.5 | Storage and file formats | Row and column storage, Parquet, ORC and Avro internals, encodings and compression, object storage | L2–L5 |
| 10.6 | Ingestion | Batch and incremental loads, CDC from PostgreSQL logical replication (Debezium, and a small reader in Rust), APIs and files, schema drift | L2–L5 |
| 10.7 | Orchestration | DAGs, schedules, backfills, idempotent tasks; Airflow and Dagster | L2–L5 |
| 10.8 | Transformation with dbt | ELT against ETL, models, tests, documentation, incremental models, analytics engineering | L2–L4 |
| 10.9 | Data warehouses | MPP, columnar and vectorized execution; Snowflake, BigQuery, Redshift, ClickHouse and DuckDB compared | L2–L5 |
| 10.10 | Data quality and contracts | Tests, anomaly checks, contracts with producing teams, data observability | L2–L5 |
| 10.11 | Serving data | BI and dashboards, the semantic layer, data apps, reverse ETL, data products | L1–L4 |
| 10.12 | Metadata, lineage and governance | Catalogs, lineage with OpenLineage, access control, masking and tokenization, GDPR and the EU AI Act in practice | L2–L5 |

## Part XI: Data platforms at scale

Part XI covers the engines behind big batch and streaming workloads, and how to assemble them into a platform.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 11.1 | Distributed data processing | From MapReduce to Spark: partitions, shuffles, joins at scale, DAG scheduling; DataFusion in Rust | L3–L5 |
| 11.2 | Spark in practice | DataFrames and SQL, skew, caching, tuning, reading the Spark UI | L3–L5 |
| 11.3 | Lakehouse table formats | Iceberg, Delta Lake and Hudi internals, snapshots, schema and partition evolution, compaction | L3–L5 |
| 11.4 | Kafka in depth | Partitions, replication, consumer groups, retention and compaction, schema registry, Kafka Connect | L3–L5 |
| 11.5 | Stream processing | Flink and Rust stream processors, event time, windows, state, checkpoints, exactly-once | L3–L6 |
| 11.6 | Real-time analytics | Streaming into OLAP stores (ClickHouse, Druid, Pinot), materialized views, real-time features | L3–L5 |
| 11.7 | Query engines | Trino and how distributed query engines plan and execute; querying across stores | L4–L6 |
| 11.8 | Data platform architecture | Warehouse, lake or lakehouse; data mesh and data fabric; build against buy; cost control | L4–L5 |
| 11.9 | Capstone: the Rides data platform | CDC into the lakehouse, dbt models, streaming surge metrics, dashboards and features for ML | L3–L5 |

## Part XII: Classical machine learning

Part XII is where the math pays off: each method is derived from first principles, built from scratch in Python and Rust, then compared with the library version. These methods still power much of industry, especially on tabular data.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 12.1 | [Linear regression](part-12-classical-machine-learning/01-linear-regression/README.md) | Least squares, normal equations, the projection view, the Gaussian-likelihood view, gradient descent | L1–L6 |
| 12.2 | [Regularization](part-12-classical-machine-learning/02-regularization/README.md) | Ridge, lasso and elastic net, read as Bayesian priors | L2–L5 |
| 12.3 | [Logistic regression and GLMs](part-12-classical-machine-learning/03-logistic-regression-and-glms/README.md) | Sigmoid and softmax, cross-entropy, generalized linear models | L1–L5 |
| 12.4 | [Evaluation and metrics](part-12-classical-machine-learning/04-evaluation-and-metrics/README.md) | MSE, accuracy, precision, recall, F1, ROC-AUC, calibration, choosing a metric | L1–L4 |
| 12.5 | [Statistical learning theory](part-12-classical-machine-learning/05-statistical-learning-theory/README.md) | Bias–variance, PAC learning, VC dimension, Rademacher complexity, generalization bounds, double descent | L3–L6 |
| 12.6 | [k-NN and naive Bayes](part-12-classical-machine-learning/06-k-nn-and-naive-bayes/README.md) | Instance-based learning; generative vs discriminative models | L1–L4 |
| 12.7 | [SVMs and kernel methods](part-12-classical-machine-learning/07-svms-and-kernel-methods/README.md) | Maximum margin, the dual problem, the kernel trick, reproducing kernel Hilbert spaces | L2–L6 |
| 12.8 | [Decision trees](part-12-classical-machine-learning/08-decision-trees/README.md) | Splitting criteria, pruning, interpretability | L1–L4 |
| 12.9 | [Ensembles](part-12-classical-machine-learning/09-ensembles/README.md) | Bagging, random forests, gradient boosting (XGBoost, LightGBM, CatBoost) | L2–L5 |
| 12.10 | [Clustering](part-12-classical-machine-learning/10-clustering/README.md) | k-means, Gaussian mixtures and EM, hierarchical clustering, DBSCAN | L1–L5 |
| 12.11 | [Dimensionality reduction](part-12-classical-machine-learning/11-dimensionality-reduction/README.md) | PCA via SVD, ICA, t-SNE, UMAP | L2–L5 |
| 12.12 | [Probabilistic models](part-12-classical-machine-learning/12-probabilistic-models/README.md) | Bayesian networks, hidden Markov models, Gaussian processes, MCMC, variational inference | L3–L6 |
| 12.13 | [Time series](part-12-classical-machine-learning/13-time-series/README.md) | Stationarity, ARIMA, state-space models, forecasting with ML | L2–L5 |
| 12.14 | [Recommender systems](part-12-classical-machine-learning/14-recommender-systems/README.md) | Collaborative filtering, matrix factorization, learning to rank | L2–L5 |
| 12.15 | [Anomaly detection](part-12-classical-machine-learning/15-anomaly-detection/README.md) | Statistical methods, isolation forests, one-class models | L2–L4 |
| 12.16 | [Causal inference](part-12-classical-machine-learning/16-causal-inference/README.md) | Correlation vs causation, A/B testing with variance reduction (CUPED) and ratio metrics, causal graphs, uplift modeling | L2–L6 |

## Part XIII: Neural networks and deep learning fundamentals

Part XIII builds a neural network library by hand before relying on a framework. Its centerpiece is a small autograd engine, written first in Python and then in Rust.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 13.1 | The perceptron | Artificial neurons, linear separability, the perceptron convergence theorem | L1–L4 |
| 13.2 | Multilayer perceptrons | Layers, activations, the universal approximation theorem | L1–L5 |
| 13.3 | Backpropagation | A full derivation with matrix calculus; computational graphs | L2–L5 |
| 13.4 | Autograd from scratch | A minimal reverse-mode autodiff engine in Python, then Rust | L3–L5 |
| 13.5 | Loss functions | Cross-entropy, MSE and others, derived from likelihood and information theory | L2–L4 |
| 13.6 | Optimizers | SGD, momentum, Adam and AdamW, learning-rate schedules, second-order ideas | L2–L6 |
| 13.7 | Making deep networks trainable | Initialization, vanishing and exploding gradients, normalization layers, residual connections | L3–L5 |
| 13.8 | Regularization | Weight decay, dropout, data augmentation, early stopping | L2–L4 |
| 13.9 | Training in practice | Reading loss curves, debugging, hyperparameter search, reproducibility | L2–L5 |
| 13.10 | Hardware for deep learning | CPUs vs GPUs vs TPUs, memory hierarchy, why matrix multiplication rules everything | L2–L5 |
| 13.11 | Theory of deep learning | Loss landscapes, implicit regularization, neural tangent kernel, why overparameterized networks generalize | L5–L6 |

## Part XIV: Deep learning architectures

Part XIV follows the architectures that made deep learning work, ending with the Transformer that underlies today's large models. Its capstone builds a small GPT-style model from scratch.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 14.1 | Convolutional networks | Convolution math, pooling, ResNets, why convolutions suit images | L1–L5 |
| 14.2 | Computer vision tasks | Classification, detection, segmentation, tracking | L2–L5 |
| 14.3 | Recurrent networks | RNNs, LSTMs and GRUs, backpropagation through time | L2–L4 |
| 14.4 | Embeddings and representation learning | word2vec, contrastive learning, what a learned representation is | L1–L5 |
| 14.5 | Attention | Scaled dot-product attention derived step by step, multi-head attention | L1–L5 |
| 14.6 | The Transformer | The full architecture layer by layer, positional encodings including RoPE, a GPT from scratch | L1–L6 |
| 14.7 | Self-supervised learning | Masked modeling, contrastive and predictive objectives | L3–L6 |
| 14.8 | Vision and multimodal models | Vision Transformers, image–text models such as CLIP, audio models | L2–L5 |
| 14.9 | Graph neural networks | Message passing, graph convolutions, applications | L3–L5 |
| 14.10 | Beyond the standard Transformer | Mixture of experts, state-space models such as Mamba, efficient attention | L4–L6 |

## Part XV: Reinforcement learning

Part XV comes before generative AI because the methods that turn language models into assistants (RLHF and its successors) are reinforcement learning methods.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 15.1 | Learning from rewards | The agent–environment loop, rewards, where RL is used | L1–L2 |
| 15.2 | Bandits and exploration | Multi-armed bandits, regret, UCB, Thompson sampling | L2–L5 |
| 15.3 | Markov decision processes | States, actions, policies, value functions, Bellman equations | L2–L5 |
| 15.4 | Dynamic programming | Value iteration, policy iteration, convergence via contraction mappings | L3–L6 |
| 15.5 | Learning from experience | Monte Carlo, temporal-difference learning, Q-learning, SARSA | L2–L5 |
| 15.6 | Deep RL | Deep Q-networks, replay buffers, target networks | L3–L5 |
| 15.7 | Policy gradients | The policy gradient theorem, REINFORCE, actor–critic, PPO | L3–L6 |
| 15.8 | Model-based and offline RL | World models, planning, learning from fixed datasets | L4–L6 |
| 15.9 | RL in the real world | Reward design, simulation, safety, multi-agent settings | L3–L5 |

## Part XVI: Generative AI and large language models

Part XVI explains how today's most complex models work: how they generate, how they are trained at scale, how they become assistants, and how they are evaluated and made safe.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 16.1 | Generative modeling | What it means to model a distribution; likelihood-based vs implicit models | L1–L4 |
| 16.2 | Autoencoders and VAEs | The evidence lower bound (ELBO) derived, the reparameterization trick | L2–L6 |
| 16.3 | GANs | The minimax game, its optimum, why training is unstable | L2–L5 |
| 16.4 | Flows and autoregressive models | Normalizing flows, change of variables, autoregressive factorization | L3–L6 |
| 16.5 | Diffusion and flow matching | Score matching, the DDPM derivation, the SDE view, flow matching, guidance | L1–L6 |
| 16.6 | Tokenization | BPE, unigram and byte-level tokenizers, and their side effects | L2–L4 |
| 16.7 | Language models | From n-grams to neural models, next-token prediction, perplexity | L1–L4 |
| 16.8 | Pretraining LLMs | Data pipelines and filtering, objectives, training recipes and stability | L2–L6 |
| 16.9 | Scaling laws and compute | Compute-optimal training, what scaling predicts and what it does not | L3–L6 |
| 16.10 | Distributed training | Data, tensor, pipeline and sequence parallelism, sharded optimizers | L4–L6 |
| 16.11 | Post-training | Supervised fine-tuning, reward models, RLHF, DPO | L2–L6 |
| 16.12 | Reasoning models | Chain of thought, RL with verifiable rewards, test-time compute | L2–L6 |
| 16.13 | Efficient fine-tuning | LoRA, QLoRA and other adapters | L2–L5 |
| 16.14 | Inference | Sampling, the KV cache, quantization, speculative decoding, batching | L2–L6 |
| 16.15 | Multimodal generative models | Vision-language models, image, audio and video generation | L2–L5 |
| 16.16 | Evaluating models | Benchmarks, contamination, human evaluation, model-graded evaluation | L2–L5 |
| 16.17 | Interpretability | Probing, attribution, mechanistic interpretability, sparse autoencoders | L3–L6 |
| 16.18 | Alignment and safety | Specification, robustness, red-teaming, scalable oversight | L1–L6 |

## Part XVII: Building AI applications

Part XVII is for engineers who build products on top of trained models, from a first API call to agents, MCP servers and voice applications running in production. Its backend prerequisites are in Part VI.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 17.1 | Working with model APIs | Calling hosted and open models, tokens, context windows, cost basics | L1–L3 |
| 17.2 | Prompt and context engineering | Instructions, examples, structured output, managing long context | L1–L4 |
| 17.3 | Embeddings and vector search | Embedding models, similarity, vector databases, approximate nearest-neighbor indexes | L2–L5 |
| 17.4 | Retrieval-augmented generation | Chunking, retrieval, reranking, grounding, citing sources | L2–L5 |
| 17.5 | Tool use and agents | Function calling, planning loops, memory, multi-agent patterns | L2–L5 |
| 17.6 | Fine-tuning for applications | When to fine-tune vs prompt vs retrieve, data preparation, evaluation | L3–L5 |
| 17.7 | Evaluating AI applications | Test sets, model-graded evaluation, regression testing, online metrics | L2–L5 |
| 17.8 | Security and guardrails | Prompt injection, data leakage, jailbreaks, output filtering, permissions | L2–L5 |
| 17.9 | Cost, latency and reliability | Caching, routing between models, streaming, fallbacks, rate limits | L3–L5 |
| 17.10 | Classic ML products | Search ranking, recommendations, fraud detection, forecasting, end to end | L2–L5 |
| 17.11 | Model Context Protocol and tool ecosystems | MCP hosts, clients and servers; an MCP server in Rust and in Python; permissions and sandboxing | L2–L5 |
| 17.12 | Agent engineering in practice | The agent loop and its harness, memory, planning patterns, frameworks against from scratch, tracing and evaluating agents | L3–L5 |
| 17.13 | Voice and multimodal applications | Speech to text, text to speech, realtime voice agents, image inputs, latency budgets | L2–L4 |

## Part XVIII: ML engineering and MLOps

Part XVIII turns a model that works in a notebook into a system that runs reliably in production. It builds on the general practice of Parts IX and XI and adds what is specific to ML; its performance and inference chapters are where Rust earns its place.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 18.1 | The ML project lifecycle | Framing the problem, baselines, iteration, shipping, retiring a model | L1–L4 |
| 18.2 | Experiment tracking | Logging runs, comparing results, model registries | L2–L3 |
| 18.3 | Data and model versioning | Versioned datasets, lineage, reproducible training | L2–L4 |
| 18.4 | Training pipelines | Orchestration, scheduling, retraining, feature pipelines | L3–L5 |
| 18.5 | Deploying and serving models | Batch vs online, APIs, containers, autoscaling, Rust inference services | L2–L5 |
| 18.6 | Monitoring and drift | Data and concept drift, alerting, feedback loops | L3–L5 |
| 18.7 | Testing and CI/CD for ML | Unit, data and model tests; continuous training and delivery | L3–L5 |
| 18.8 | Performance engineering | Profiling, memory, mixed precision, CUDA basics, custom kernels | L4–L6 |
| 18.9 | Distributed systems for ML | Clusters, schedulers, distributed data processing, fault tolerance | L4–L6 |
| 18.10 | Edge and on-device ML | Model compression, quantization, WebAssembly, mobile and embedded targets | L3–L5 |
| 18.11 | LLM inference engineering | Serving engines (vLLM, SGLang, TensorRT-LLM), continuous batching, PagedAttention, prefill and decode, parallelism for serving, time to first token, autoscaling and cold starts | L3–L6 |

## Part XIX: AI systems architecture and leadership

Part XIX is written for staff engineers, architects and leaders: how to design whole AI systems, choose between options, control cost and risk, and run AI teams. It ends with an architecture review of the whole Rides platform.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 19.1 | ML system design | From requirements to architecture: the method of 8.13 applied to ML, with worked case studies | L3–L5 |
| 19.2 | Reference architectures | Batch scoring, real-time inference, streaming, recommendation, search | L4–L5 |
| 19.3 | Data and feature platforms | Feature stores, lakehouses, data contracts, real-time features | L4–L5 |
| 19.4 | LLM platform architecture | Model gateways, routing, caching, prompt management, evaluation pipelines, observability | L4–L6 |
| 19.5 | Agent system architecture | Orchestration, state, tool permissions, human review, failure handling | L4–L6 |
| 19.6 | Build vs buy | Hosted vs open models, vendor selection, lock-in, total cost of ownership | L4–L5 |
| 19.7 | Cost and capacity | GPU economics, training and inference cost models, capacity planning | L4–L5 |
| 19.8 | Reliability and security architecture | SLOs for ML, threat modeling, supply-chain security, access control | L4–L6 |
| 19.9 | Responsible AI and governance | Fairness, explainability, model documentation, audits | L1–L5 |
| 19.10 | Regulation and compliance | Major AI regulations and standards, risk classification, compliance processes | L1–L5 |
| 19.11 | AI strategy and leading teams | Choosing problems, team structures, hiring by level, measuring impact | L1–L5 |
| 19.12 | Capstone: the whole Rides platform | An architecture review of software, data and AI together: SLOs, cost, risks, a design document | L4–L5 |

## Part XX: Research and the frontier

Part XX helps readers move from using results to producing them. It also gathers the frontier layers of every chapter, in every track, into one map of open problems.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 20.1 | Reading research papers | How a paper is built, reading strategies, judging claims | L2–L6 |
| 20.2 | Reproducing results | Re-implementing papers, matching baselines, reporting differences | L3–L6 |
| 20.3 | Running experiments | Hypotheses, ablations, statistical significance, compute budgets | L3–L6 |
| 20.4 | Writing and publishing | Structure, figures, peer review, open-source releases | L4–L6 |
| 20.5 | Open problems | Generalization, reasoning, efficiency, alignment, interpretability, data limits | L4–L6 |
| 20.6 | Keeping up | Following the field without drowning: sources, habits, filtering hype | L1–L6 |
| 20.7 | The frontier of software engineering | AI-augmented development, assuring continuously evolving systems, engineering AI-enabled systems, following the [SEI national agenda](https://www.sei.cmu.edu/go/national-agenda) | L4–L6 |

## Part XXI: Careers and the work around the code (optional)

Part XXI covers the roles and skills that roadmaps list beside the code: working with customers, teaching developers, deciding as an architect, leading teams. It is optional and written last.

| Ch | Chapter | What it covers | Levels |
| --- | --- | --- | --- |
| 21.1 | The engineering career ladder | Intern to principal, what changes at each step, individual contributor and manager tracks | L1–L5 |
| 21.2 | Technical communication | Design docs and RFCs, documentation, presenting technical work | L1–L5 |
| 21.3 | Interviews | Coding, system design, ML and data design, behavioral rounds; preparing at each level | L1–L5 |
| 21.4 | Forward deployed engineering | Discovery and scoping, building in a customer's environment, ROI, scope against speed against quality, feedback to product | L3–L5 |
| 21.5 | Developer relations | Developer experience, docs and SDKs, content, talks, community, measuring impact | L2–L4 |
| 21.6 | The software architect | Application, solution and enterprise architecture, decision making, stakeholders, frameworks such as TOGAF at a glance | L4–L5 |
| 21.7 | Leading engineering teams | Tech lead and engineering manager roles, planning, hiring, growing people | L4–L5 |
| 21.8 | Product thinking for engineers | Users, metrics, experiments, working with product managers and designers | L2–L4 |

## Where shared topics live

Some topics appear in more than one part. One chapter keeps the view its own readers need, another part teaches the full discipline, and each links to the other.

| Topic | The focused view | The full discipline |
| --- | --- | --- |
| SQL | 3.2: basics to window functions, for analysis | 6.5: transactions and internals; 10.4: performance and incremental SQL |
| Pipelines and lakehouses | 3.8: the ML practitioner's view, built small and from scratch | X and XI: the full discipline and its standard tools |
| Testing, Git, code review | 2.11: the basics for ML code | 5.5 and 5.12: testing and team workflows in general; 6.15: services |
| Serving | 18.5: models behind an API | Part VI: building any service, which 18.5 links to |
| Containers and CI/CD | 18.5 and 18.7: what is specific to ML | 9.4 and 9.8: the general practice |
| Distributed systems | 16.10 distributed training, 18.9 clusters for ML | Part VIII: the general theory |
| System design | 19.1: ML system design, built on 8.13 | 8.13 and 8.14: the general method and case studies |
| Inference | 16.14: the algorithms (KV cache, sampling, quantization) | 18.11: serving systems and their operation |
| Privacy and governance | 3.9 for datasets, 19.9 and 19.10 for AI | 10.12: for a data platform |
| Roles | 0.8: the map of roles | Part XXI: the roles in depth |

## Appendices

The appendices are reference material that every chapter links into, so no chapter has to repeat it.

| App | Title | What it holds |
| --- | --- | --- |
| A | Math reference | Key definitions, identities and results from Part I on a few pages |
| B | Notation | Every symbol used in the series, with its meaning and first appearance |
| C | Glossary | Every technical term, defined in plain words, with a link to its chapter |
| D | Python reference | Idioms, NumPy and PyTorch cheat sheets, common errors |
| E | Rust reference | Ownership rules, traits, the crates used in the series (backend crates included), common compiler errors |
| F | Datasets and benchmarks | Every dataset used, including the Rides platform data, with its license, size and typical scores |
| G | Interview question bank | All chapter interview questions, grouped by level and role, including coding, system design and data rounds |
| H | Further reading | Books, courses and papers by topic and level |
| I | Cheat sheets | One page per part: key formulas, decisions and defaults |
| J | SQL reference | Statements, functions and window functions, with dialect notes for PostgreSQL, DuckDB and ClickHouse |
| K | Linux and shell reference | Everyday commands, permissions, processes, pipes and scripting idioms |
| L | HTTP and networking reference | Methods, status codes, headers, ports, DNS records and TLS terms |
| M | Cloud services | Compute, storage, database, networking and identity services matched across AWS, Google Cloud and Azure |

## Conventions

The same rules apply in every chapter, so readers only learn them once.

- Language: plain English. Every technical term is defined at first use and linked to the Glossary.
- Notation: bold lowercase for vectors (x), uppercase for matrices (X), hats for estimates (ŷ). Every symbol is defined next to the formula that introduces it and listed in Appendix B.
- Code: Rust for services, tools and engines built from scratch; Python where the industry standard is Python (analysis, ML, orchestration, dbt, PySpark); TypeScript for the front end; SQL throughout; Python (FastAPI), C# (ASP.NET Core) and Java (Spring Boot) as comparison stacks in Part VI. Every listing runs and has a test, in a companion Git repo laid out chapter by chapter.
- Versions: the newest stable release of every language, runtime and tool that is at least 14 days old, and the newest LTS where a project has LTS lines; nothing past end of life. The baseline on 5 December 2026 is Python 3.15, Rust 1.100, Node.js 26 LTS, TypeScript 7.0, Java 25 LTS, .NET 10 LTS and PostgreSQL 19. Each chapter states the versions it was checked against, with the date, and links their official documentation.
- Packages from others: our own code first. A new package is at least six months old, has a fixed version, and is compared with the known problems before a chapter is published (0.9).
- GitHub: the finished chapters with their pictures, and all code, are in the public repository github.com/omerekmen/zero-to-frontier-software-data-and-ai. Text and pictures are licensed under CC BY-NC-SA 4.0, code under MIT.
- The simplest modern way first: when a newer version makes a task shorter, the chapter teaches that way, with less code, fewer dependencies and smaller files. A tooltip or a toast, for example, uses the Popover API and CSS anchor positioning rather than a library. Browser features are used once they are Baseline; older ways appear only where readers will meet them in existing code.
- Tools: one main tool per category is taught and the others compared: Airflow, dbt, Iceberg, Kafka, Flink with a stream processor in Rust, DuckDB and ClickHouse, Kubernetes on kind, OpenTofu, Prometheus with OpenTelemetry.
- Numbers: every number comes from a saved run, and timings are ranges over four runs. Single-node systems run for real; multi-node behaviour runs as several local processes; cloud configuration is checked offline unless a sandbox account is available.
- Sources: claims about tools, models, benchmarks and regulations link to their source, with an as-of date.
- Staying current: fast-moving chapters (0.7, the tool chapters of Parts VI, VII, IX and XI, and Parts XVI, XVII and XIX) carry a "last reviewed" date and are revisited; foundational chapters change rarely.

## How the series lives in Docs

The series has 262 chapters in 22 parts, plus 13 appendices. This doc is its home page: front matter, table of contents and reading paths.

1. One doc per part, one tab per chapter, with tabs named like "12.1 Linear regression". Each part doc opens with an overview tab that links back here.
2. One appendices doc, one tab per appendix. The Glossary and Notation tabs grow as chapters are written.
3. Chapters link to their prerequisites and to related chapters, so readers can jump across parts.
4. Readers comment inline; corrections are made in place, and each chapter shows when it was last reviewed.

| Part | Chapters | Writing status |
| --- | --- | --- |
| [0. Orientation](part-00-orientation/README.md) | 10 | In review |
| [I. Mathematical foundations](part-01-mathematical-foundations/README.md) | 12 | In review |
| [II. Programming and tools](part-02-programming-and-tools/README.md) | 11 | In review |
| [III. Data](part-03-data/README.md) | 9 | In review |
| [IV. How software works](part-04-how-software-works/README.md) | 12 | In review |
| [V. Software design and construction](part-05-software-design-and-construction/README.md) | 13 | In review |
| [VI. Backend engineering with Rust](part-06-backend-engineering-with-rust/README.md) | 18 | Drafting |
| VII. Front-end engineering | 15 | Planned |
| VIII. Distributed systems and system design | 14 | Planned |
| IX. Infrastructure, DevOps and SRE | 12 | Planned |
| X. Data engineering | 12 | Planned |
| XI. Data platforms at scale | 9 | Planned |
| [XII. Classical machine learning](part-12-classical-machine-learning/README.md) | 16 | In review |
| XIII. Neural networks | 11 | Planned |
| XIV. Deep learning architectures | 10 | Planned |
| XV. Reinforcement learning | 9 | Planned |
| XVI. Generative AI and LLMs | 18 | Planned |
| XVII. Building AI applications | 13 | Planned |
| XVIII. ML engineering and MLOps | 11 | Planned |
| XIX. Architecture and leadership | 12 | Planned |
| XX. Research and the frontier | 7 | Planned |
| XXI. Careers (optional) | 8 | Planned |
| Appendices | 13 | Planned |

## Next step

Parts 0 to III are drafted and in review: all ten chapters of [Part 0](part-00-orientation/README.md), with ten Python scripts and one tested Rust crate; all twelve chapters of [Part I](part-01-mathematical-foundations/README.md), with 18 Python scripts and 11 tested Rust crates; all eleven chapters of [Part II](part-02-programming-and-tools/README.md), with 67 Python scripts, six tested Rust packages (one of them a Python extension module) and a small ML project with its own lockfile, tests and continuous-integration script; and all nine chapters of [Part III](part-03-data/README.md), with 62 Python scripts and nine tested Rust crates. All sixteen chapters of Part XII are drafted and in review as well: 12.1, Linear regression, 12.2, Regularization (seven Python scripts and two tested Rust crates), 12.3, Logistic regression and GLMs (ten Python scripts and two tested Rust crates), 12.4, Evaluation and metrics (seven Python scripts and two Rust crates), 12.5, Statistical learning theory (seven Python scripts and two tested Rust crates), 12.6, k-NN and naive Bayes (eleven Python scripts and two tested Rust crates), 12.7, SVMs and kernel methods (ten Python scripts and two tested Rust crates), 12.8, Decision trees (eight Python scripts and two tested Rust crates), 12.9, Ensembles (thirteen Python scripts and two tested Rust crates), 12.10, Clustering (twenty Python scripts and two tested Rust crates), 12.11, Dimensionality reduction (twenty-four Python scripts and two tested Rust crates), 12.12, Probabilistic models (thirty-one Python scripts and two tested Rust crates), 12.13, Time series (twenty-six Python scripts and two tested Rust crates), 12.14, Recommender systems (thirty-one Python scripts and two tested Rust crates), 12.15, Anomaly detection (thirty-four Python scripts and two tested Rust crates), and 12.16, Causal inference (twenty-seven Python scripts and one tested Rust crate), are in [Part XII](part-12-classical-machine-learning/README.md).

Part IV, the foundation that every new track needs, is complete as well. All twelve chapters are written and in review, in [Part IV](part-04-how-software-works/README.md): 4.1, What an application is, 4.2, How a computer runs a program, 4.3, Operating systems, 4.4, Linux and the shell, 4.5, Concurrency, 4.6, Networks, 4.7, DNS, domains and hosting, 4.8, HTTP and the web, 4.9, Cryptography and HTTPS, 4.10, What a server is, 4.11, Data structures and algorithms, and 4.12, Algorithmic problem solving.

Part V, about design and construction, is complete, too. All thirteen chapters are written and in review, in [Part V](part-05-software-design-and-construction/README.md): 5.1, Programming paradigms, 5.2, Clean code, 5.3, Design principles, 5.4, Design patterns, 5.5, Testing software, 5.6, Refactoring and legacy code, 5.7, Domain-driven design, 5.8, Application architecture, 5.9, Architectural styles, 5.10, API design, 5.11, Documenting and deciding, 5.12, Working as a software team, and 5.13, AI-assisted software development.

Part VI, the backend in Rust, has begun. The first nine of its eighteen chapters are written and in review, in [Part VI](part-06-backend-engineering-with-rust/README.md): 6.1, The backend engineer's job, 6.2, Async Rust, 6.3, An HTTP service from scratch, 6.4, REST and gRPC APIs in Rust, 6.5, Relational databases in depth, 6.6, Data access in Rust, 6.7, Beyond relational, 6.8, Caching, and 6.9, Authentication and authorization.

Writing continues in this order, the backend before the data parts because their capstones ingest from it:

1. Parts VI and VII: the Rides backend, then its web apps. The next chapter is 6.10, Web and API security.
2. Part X: data engineering on top of the running backend.
3. Parts XIII to XVI: deep learning and LLMs.
4. Parts VIII, IX and XI: scale, operations and data platforms.
5. Parts XVII and XVIII with their new chapters, then XIX, XX, XXI and the appendices.
6. Afterwards, as an advanced track: libraries from scratch, in Rust and in Python, for the software side and for the data side.

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](LICENSE) · Code: [MIT](LICENSE-CODE)</sub>
