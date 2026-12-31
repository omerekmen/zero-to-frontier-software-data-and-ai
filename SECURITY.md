# Safe packages

The programs of this guide use packages from other people. Packages can be attacked, so these rules hold for every one that is added. Chapter [0.9](part-00-orientation/09-your-workstation.md) explains them, with the commands.

1. **Our own code first.** 85 of the 169 Rust packages here use nothing from outside. Packages from others are there for comparison, or for work that takes years.
2. **Old enough.** A new package is at least six months old, its version at least 14 days, and its code is public. There is [one exception](#one-exception-on-december-29-2026).
3. **Small packages only for comparison.** A package with fewer than 10,000 downloads in 90 days appears only in a crate whose name ends in `-ext`, and only after its source was searched for network access, started programs and build scripts.
4. **Exact versions.** Every Rust package has a `Cargo.lock` with checksums. The tested Python versions are listed in [`part-00-orientation/code/packages`](part-00-orientation/code/packages). A script with a package of its own has its lock file next to it, such as `vault.py.lock` in chapter 4.9.
5. **Checked before publishing.** Lock files with `cargo audit`, Python versions with the known problems that PyPI lists, and the packages of all languages with the [reviewed list of GitHub](https://github.com/github/advisory-database). Data that a script downloads are compared with a saved SHA-256.

## One exception, on December 29, 2026

`actix-http` 3.23.3 in chapter 6.3 came out on December 19, 2026, and was ten days old when it moved in. Rule 2 would have taken 3.23.0. But the three versions after it repair five known problems, among them one about where a letter ends. Here, a mistake that everybody can read about is worse than a version that is too young.

So the check was done by hand. The package on crates.io is the same as the public code of this version (commit `dff4fa146afd`). The 1,971 lines that have changed since 3.23.0 were searched for network access, started programs, `unsafe` and build scripts, and there were none. The exception holds for this version only, and nothing else in the lock files of chapter 6.3 is younger than 14 days.

## Whole programs from others

Chapter 6.7 opens four databases of others: Redis, MongoDB, Cassandra and Neo4j. They come as official images from Docker Hub, and [`others.py`](part-06-backend-engineering-with-rust/code/ch6_7/others.py) names each of them by its fingerprint (`@sha256:…`). So nobody can give us something else under the same name. No port of them is open to the outside, because these databases ask for no password here. Everything is thrown away at the end. All other programs of this chapter work without them. Chapters 6.8 and 6.9 open Redis once more, in the same way and from the same image.

## Packages for a door, on December 31, 2026

Chapter 6.9 lets people in, so its packages were looked at more closely than others. In Rust, these are `argon2` 0.6.0, `webauthn-rs` 0.6.3 and `jsonwebtoken` 12.0.0, and `bcrypt`, `scrypt` and `pbkdf2` for one measurement. All 328 versions in the lock file of `rides/` are at least 14 days old. For this, 19 of them had to be held back, because `cargo` would have taken newer ones. Neither RustSec nor the list of GitHub knows a problem of a version that is built.

Two things were left out. The library for OpenID Connect in Rust was two days old, and brought along `rsa` 0.9 with a known weakness (RUSTSEC-2023-0071). And whatever the chapter builds by hand, such as passkeys, tokens and Argon2id, is there to understand it: the house itself takes the libraries.

In ASP.NET Core Identity, two problems were repaired on December 10, 2026 ([CVE-2026-136581](https://github.com/advisories/GHSA-47j5-f64q-w7xc) and CVE-2026-133289). The chapter uses 10.0.16, in which both are repaired.

## Known problems on December 31, 2026

| Package | Where | What it means here |
| --- | --- | --- |
| quick-xml 0.39.4 | Part II, `ch2_9`, through Polars | Slow or hungry on prepared answers of cloud storage; the programs read only local files |
| zip 0.6.6, zstd-safe 5.0.2 | Part II, `ch2_9`, in `Cargo.lock` | Belong to an optional part of Burn that is switched off, and are never built. The two warnings that GitHub shows for this repository are about zip |
| LightGBM 4.7.0 (CVE-2026-92786) | 12.9 | A prepared model file can write outside its memory; never load a model file from a stranger |
| Pillow 13.0.0 (CVE-2026-137940) | 2.5 | A crash in `ImageMath`, which the programs do not use |
| perpetual 2.6.2 (RUSTSEC-2024-0451) | 12.9 | Concerns programs that call its module `histogram` directly; ours only trains models |
| backoff 0.4.0, instant 0.1.13 | 6.3, `others/`, through ntex | Nobody looks after them any more (RUSTSEC-2025-0012, RUSTSEC-2024-0384); only in the comparison of nine frameworks |
| chrono, chrono-tz, humantime, paste, bincode, fxhash, custom_derive | Parts II, III and XII, nearly always through other packages such as Polars and Arrow. In 6.6 and 6.9, chrono only stands in a `Cargo.lock`, and is never built | Nobody looks after them any more (RUSTSEC-2026-0543, 2026-0555, 2026-0542, 2024-0436, 2025-0141, 2025-0057, 2025-0058). No other problem of these versions is known |
| plexus-utils 3.5.1 and 3.6.0, commons-lang3 3.16.0 | 6.3 and 6.4, `stacks/java`, through the plugins of Maven | They only run while the Java houses are built, and are not part of them |
| Neo4j 5.26.35, the image | 6.7, `others.py` | It writes some signs into its log as they come, and somebody who opens this log as a web page could be fooled (GHSA-xr72-g735-4vwp, low). It is repaired in the newer line 2026, and we stay with the line that has long support. Our box lives for a minute, and nobody opens its log |
| redis 1.8.5, the crate | 6.8, 6.9 | A cache that is built into the crate can take one question for another one, if their words are the same without the blanks. This part is switched off here, and never built |

Except for perpetual, redis and Neo4j, there is no repaired version yet, or the package that brings them along does not allow it. The repaired perpetual 2.7.1 came out on December 22, 2026, and the repaired redis 1.8.6 on December 26. Both move in when they are 14 days old.

If there is a repaired version, we take it, even if another package asks for the old one. In chapter 6.3, this is Tomcat 11.0.30. In chapter 6.4, it is Guava 33.7.2: the library for gRPC in Java brings 33.6.0 along, and a prepared file can make it ask for far too much memory (CVE-2026-102554). In both cases, a few words in `pom.xml` are enough.

## Versions from before these rules

The rules date from December 23, 2026. On that day, 42 of the 1,249 Rust versions in the lock files and 33 of the 172 Python versions in the lists were younger than 14 days. The new lines of the 42 Rust versions were searched for downloads, started programs and changed build scripts, and nothing suspicious was found. 20 of the 33 Python versions carry a signed proof on PyPI that the workflow of their own project uploaded them. All of them are 14 days old from January 6, 2027 on.

## Something looks wrong?

Do not run the program, and open an [issue](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai/issues). If the details could help an attacker, leave them out and say only that you found something.
