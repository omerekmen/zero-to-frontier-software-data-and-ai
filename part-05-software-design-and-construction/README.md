# Part V: Software design and construction

[Contents](../README.md) · [Roadmap](../ROADMAP.md)

A program is written once, and then it is read and changed for many years, often by people who have never met its author. This part is about code that can bear this. It begins with a single function and ends with a whole team, and it asks the same question again and again: **what will the next change cost?** In every chapter, somebody at Rides wants something that nobody has planned, and you see which design survives it.

## Chapters

| Ch | Chapter | What it covers | Levels | Status |
| --- | --- | --- | --- | --- |
| 5.1 | [Programming paradigms](01-programming-paradigms.md) | Procedural, object-oriented and functional programming, and how Python and Rust support each | L1–L3 | In review |
| 5.2 | [Clean code](02-clean-code.md) | Naming, small functions, cohesion, comments, error handling, style and linters | L1–L3 | In review |
| 5.3 | [Design principles](03-design-principles.md) | SOLID, DRY, YAGNI, coupling and cohesion, composition over inheritance, the Law of Demeter | L2–L4 | In review |
| 5.4 | [Design patterns](04-design-patterns.md) | Creational, structural and behavioral patterns, in Python and in Rust with traits, enums and builders | L2–L5 | In review |
| 5.5 | [Testing software](05-testing-software.md) | Unit, integration and end-to-end tests, test doubles, property-based, contract and mutation testing | L2–L5 | In review |
| 5.6 | [Refactoring and legacy code](06-refactoring-and-legacy-code.md) | Code smells, safe steps, and working with code that you did not write | L2–L4 | In review |
| 5.7 | [Domain-driven design](07-domain-driven-design.md) | A common language, entities, value objects, aggregates, repositories, bounded contexts | L3–L5 | In review |
| 5.8 | [Application architecture](08-application-architecture.md) | Layered, hexagonal and clean architecture, dependency injection, CQRS inside one service | L3–L5 | In review |
| 5.9 | [Architectural styles](09-architectural-styles.md) | Monolith, modular monolith, microservices, event-driven, serverless, and when each of them fits | L3–L5 | In review |
| 5.10 | [API design](10-api-design.md) | Resources, REST, gRPC and GraphQL, versions, pages, errors, idempotency keys, OpenAPI | L2–L5 | In review |
| 5.11 | [Documenting and deciding](11-documenting-and-deciding.md) | Requirements, C4 diagrams, architecture decision records, design documents and reviews | L2–L5 | In review |
| 5.12 | [Working as a software team](12-working-as-a-software-team.md) | Branches, code review, agile and Kanban, estimation, technical debt | L1–L4 | In review |
| 5.13 | [AI-assisted software development](13-ai-assisted-software-development.md) | Coding agents, context files, skills and hooks, reviewing generated code, where agents fail | L1–L5 | In review |

## From one function to a whole team

The part begins with a single function and then goes outwards. Every step looks at a larger piece of the same company.

![The further you read, the larger the piece you look at. Five boxes, one inside of the other: one function, a few pieces, one program, several programs, and the people. Under all of them lies a band with testing and refactoring](images/overview-1-the-further-you-read-the-larger.png)

*Five boxes, one inside of the other: one function, a few pieces, one program, several programs, and the people. Under all of them lies a band with testing and refactoring*

Two chapters stand below all the others. Tests tell you at once when a change has broken something, and refactoring improves a program in small and safe steps. Without them, even the best design becomes old, because nobody dares to touch it.

## How to read this part

Every chapter is written in layers, from L1 (no background) to L5 (architect). The level map at its beginning says which layers to read, so you can stop when you have what you need.

- **You have just learned to program.** Read 5.1 and 5.2 up to L2, and then 5.12. This is what a new colleague needs in the first weeks.
- **You write code in a team.** Read 5.1 to 5.6 up to L3. Take 5.5 early, because without tests nobody dares to change anything.
- **You come from data or machine learning.** Start with 5.2, 5.5 and 5.6. They explain how a notebook becomes a program that others can use.
- **You decide how a system is built.** Read 5.7 to 5.11 up to L5.
- **You work with a coding assistant.** Read 5.5 and 5.13. The assistant writes quickly, and you must be able to judge it.

The chapters form four groups: the code in front of you (5.1 to 5.4), the courage to change it (5.5 and 5.6), the shape of a whole system (5.7 to 5.10), and the people around it (5.11 to 5.13). The L2 layers assume a little Python (chapters [2.1](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2](../part-02-programming-and-tools/02-python-for-ml.md)), and many L3 layers also Rust (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)).

## Code and versions

The programs are in the folder [`code`](code/), with one folder for each chapter. Every program stands next to its saved output, and every measured number in the text comes from one of these outputs.

The programs were run with Python 3.15.2 and Rust 1.100.1 on Linux (Ubuntu 24.04), on a virtual machine with two cores.

---

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
