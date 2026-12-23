# 0.1 How to Use This Series

[Contents](../README.md) · [Part 0](README.md) · [0.2 What AI is →](02-what-ai-is.md) · [Code](code/)

This series teaches software, data and AI engineering from absolute zero to research level, and it is built so that you read only what you need. This chapter explains how it is organized, how to find your level, and how to use the code.

## [L1] What the series is

- **Scope:** 262 chapters in 22 parts, plus 13 appendices, covering software, data and AI engineering: the theory, the mathematics, working code (Rust and Python first, with TypeScript, C# and Java where they fit), production engineering, system architecture and current research. The full table of contents lives in [the roadmap](../ROADMAP.md).
- **Encyclopedia-style:** every chapter stands on its own. Prerequisites are listed and linked at the top, so you can enter anywhere.
- **Verified:** every code listing was run before publication, its real output is shown, and the versions it was tested with are stated.
- **One running example:** Rides, an invented ride-hailing platform, grows from part to part. Its data, its services and its models are the examples of many chapters, and chapter [0.10](10-from-app-to-model.md) shows the whole of it.

## [L1] How a chapter is layered

Every chapter is written in layers, from gentle to deep, and every layer heading carries a level tag such as \[L1\] or \[L4\]. You read down to your level and stop.

| Levels | Layers | What you get |
| --- | --- | --- |
| All | Level map, Summary, Further reading | Prerequisites, key results, where to go next |
| L1 | The big idea | The idea in plain words, with pictures and analogies |
| L2 | Formal setup, worked example, Python | Precise definitions, a calculation by hand, working code |
| L3 | Derivations, in practice, Rust | Full math, practical judgment, a second implementation |
| L4 | Theory and proofs, at scale and in production | Guarantees and their limits, running it for real |
| L5 | Architecture and trade-offs | Where it fits in a system, and how to choose |
| L6 | Frontier | Current research and open problems |
| L1–L6 | Exercises, interview questions | Practice graded by level |

## [L1] Finding your level

Find the last row that describes you, and start there. Your level can differ by topic: you might read math at L4 and Rust at L1, so choose per chapter.

| If you… | Start at |
| --- | --- |
| Have never programmed, and last did math at school | L1: read Part 0, then Parts I and II slowly |
| Can write small Python programs and know what a matrix is | L2 |
| Have built a small service, a data pipeline or a trained model on your own | L3 |
| Have run one of these in production, and can follow a proof | L4 |
| Design systems that several teams depend on | L5 |
| Read and write research papers | L6 |

The roadmap's reading-paths table also suggests where each role should start, what to read and what to go deep on.

## [L1] How to read

1. **Map first.** On a new part, read the L1 layer of every chapter to see the whole territory.
2. **Then depth.** Return to the chapters you need and read to your level.
3. **Practice.** Do the exercises at your level and one level above. Reading without practice fades within weeks.
4. **Run the code, then change it.** Break it on purpose and predict what will happen before you run it.
5. **Follow the links backwards.** When a step is unclear, the Level map names the chapter that explains it.

## [L2] Using the code

- **Bundles.** The code of every chapter is on [GitHub](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai), next to a copy of the chapter. When a chapter speaks of its [code bundle](code/), it means its folder `code` there: a `python/` folder and one Rust crate per program.
- **Python:** run a listing with `python3 file.py`, or `uv run file.py` once your environment is set up (chapter [0.9](09-your-workstation.md)).
- **Rust:** `cargo run --release` runs a program, and `cargo test` runs its tests.
- **Timings** depend on hardware. Every timing in the series states the machine it was measured on; treat it as a ratio between methods, not an absolute promise.

## [L1] Conventions

- New terms appear in *italics* or in bold where they are defined, and are collected in Appendix C.
- Formulas appear on their own lines. Bold lowercase letters are vectors (**x**), uppercase letters are matrices (X), and a hat marks an estimate (ŷ). Appendix B lists every symbol.
- Claims about tools, models, benchmarks and laws link to their sources with a date, because those facts change. Fast-moving chapters show when they were last reviewed.

## [L1] Questions and corrections

In Claude Docs, comment on any sentence in any chapter. On GitHub, open an [issue](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai/issues). Questions are answered there, and corrections are made in the chapter itself. If something looks out of date, check the chapter's date and the versions it states first: the field moves quickly.

## Summary

- Read down each chapter to your level, using the \[L1\]–\[L6\] tags, and stop there.
- Choose your level per topic, and use the Level map to fill gaps.
- Run and modify the code; do exercises at your level and one above.

## Try it

Find your role in the roadmap's reading-paths table, list the first five chapters you will read, and note your level for each.

---

[Contents](../README.md) · [Part 0](README.md) · [0.2 What AI is →](02-what-ai-is.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
