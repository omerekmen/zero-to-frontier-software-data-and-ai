# Part VI: Backend engineering with Rust

[Contents](../README.md) · [Roadmap](../ROADMAP.md)

An app is only a window. Behind it stands a house with many rooms, and most people never see one of them. In this part you build the house of Rides in Rust: the door where letters arrive, the office that decides, the shelves that remember, and the workshop at the back that goes on when everybody else has gone home. It asks the same question again and again: **what if it stops exactly here?** A letter can end in the middle, the power can fail, and the bank can say nothing for ten seconds. Ana still wants her umbrella, and she wants it only once.

## Chapters

| Ch | Chapter | What it covers | Levels | Status |
| --- | --- | --- | --- | --- |
| 6.1 | [The backend engineer’s job](01-the-backend-engineers-job.md) | What runs behind an app, the life of a request, the Rides backend, a cargo workspace for services | L1–L3 | In review |
| 6.2 | [Async Rust](02-async-rust.md) | Futures, async and await, the tokio runtime, tasks, channels, cancellation, pinning | L3–L5 | In review |
| 6.3 | [An HTTP service from scratch](03-http-service-from-scratch.md) | HTTP parsed on a TCP socket, then hyper, then axum and actix-web side by side: routing, extractors, middleware with tower, and which of the two to choose | L2–L4 | In review |
| 6.4 | [REST and gRPC APIs in Rust](04-rest-and-grpc-apis-in-rust.md) | Handlers, validation, error types, generated OpenAPI, tonic for gRPC, streaming responses | L2–L4 | In review |
| 6.5 | [Relational databases in depth](05-relational-databases-in-depth.md) | The relational model, normalization, B-tree indexes, query plans, transactions, isolation levels, locks and MVCC in PostgreSQL | L2–L5 | In review |
| 6.6 | [Data access in Rust](06-data-access-in-rust.md) | sqlx, connection pools, migrations, the N+1 problem, ORMs (Diesel, SeaORM) against plain SQL | L2–L4 | In review |
| 6.7 | [Beyond relational](07-beyond-relational.md) | Key-value, document, wide-column, search, time-series and graph stores; how to choose | L2–L5 | In review |
| 6.8 | [Caching](08-caching.md) | Cache-aside, write-through and write-behind, expiry and invalidation, stampedes, Redis from Rust | L2–L5 | In review |
| 6.9 | [Authentication and authorization](09-authentication-and-authorization.md) | Passwords (Argon2, bcrypt), two-factor codes, fingerprints and faces, passkeys, sessions and cookies, JWT, OAuth 2.0 and OpenID Connect, RBAC and ABAC, account recovery | L2–L5 | In review |
| 6.10 | Web and API security | OWASP Top 10, input validation, CORS and CSP, rate limiting, secrets, dependency audits | L2–L5 | Planned |
| 6.11 | Asynchronous work and messaging | Background jobs, queues against logs, RabbitMQ and Kafka, consumer groups, delivery guarantees | L3–L5 | Planned |
| 6.12 | Reliable events | Idempotency, the transactional outbox and inbox, change data capture, event schemas and versioning | L3–L5 | Planned |
| 6.13 | Real-time features | WebSockets, server-sent events, long polling; live driver locations | L2–L4 | Planned |
| 6.14 | Observability for services | Structured logs, metrics, distributed tracing with tracing and OpenTelemetry, health checks | L2–L5 | Planned |
| 6.15 | Testing and performance of services | Integration tests against real databases, contract tests, load tests, flame graphs, benchmarks | L3–L5 | Planned |
| 6.16 | Configuration, packaging and deployment | Twelve-factor apps, configuration and secrets, graceful shutdown, small container images for Rust | L2–L4 | Planned |
| 6.17 | Backend stacks compared | One Rides service in Rust, Python (FastAPI), C# (ASP.NET Core) and Java (Spring Boot): code, tests, throughput, latency, memory, start-up time, image size | L3–L5 | Planned |
| 6.18 | Capstone: the Rides backend | Accounts, trips, pricing, matching and payments working end to end, driven by the simulator | L3–L5 | Planned |

## From one letter to a whole house

The part begins with one letter and one answer. After every group of chapters, the backend can do something that it could not do before.

![After every group of chapters, Rides can do something new. Six steps, from one letter that is answered to the whole of Rides. Under all of them lies a band with safety, watching and tests](images/overview-1-after-every-group-of-chapters-rides.png)

*Six steps, from one letter that is answered to the whole of Rides. Under all of them lies a band with safety, watching and tests*

Three chapters belong to every step: the safe doors of 6.10, the eyes of 6.14 and the tests of 6.15. They come late, because they need something to look at. But you already meet them in the first chapter, and you will never be without them again.

## How to read this part

Every chapter is written in layers, from L1 (no background) to L5 (architect). The level map at its beginning says which layers to read, so you can stop when you have what you need.

- **You build pages or apps.** Read 6.1, 6.3 and 6.4 up to L3. Then you know what happens after the tap.
- **You write backends in another language.** Read 6.1 and 6.2, and then the chapters with a layer called *Other stacks* (6.3, 6.4, 6.6, 6.9, 6.11 and 6.15). They show the same code in Python, C# and Java, and 6.17 compares all four.
- **You come from data or machine learning.** Start with 6.5, 6.7, 6.11 and 6.12, because this is where your data is born. Then read 6.8. It is about answers that have to be quick, like those of a model.
- **Somebody calls you when it breaks at night.** Read 6.14, 6.15 and 6.16.
- **You are responsible for the data of other people.** Read 6.9 and 6.10 up to L5.

The L2 layers assume the first half of Rust (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)) and a picture of HTTP (chapter [4.8](../part-04-how-software-works/08-http-and-the-web.md)). Many L3 layers go on where chapters [4.5](../part-04-how-software-works/05-concurrency.md), [5.8](../part-05-software-design-and-construction/08-application-architecture.md) and [5.10](../part-05-software-design-and-construction/10-api-design.md) have stopped. A few of them compare Rust with Python.

## Code and versions

The programs are in the folder [`code`](code/), with one folder for each chapter. Every program stands next to its saved output, and every measured number in the text comes from one of these outputs.

The programs were run with Rust 1.100.1, Tokio 1.53.4 and Python 3.15.2 on Linux (Ubuntu 24.04), on a virtual machine with two cores. From chapter 6.5 on, PostgreSQL 19.0 keeps the data.

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
