# Safe packages

The programs of this guide use packages from other people. Packages can be attacked, so these rules hold for every one that is added. Chapter [0.9](part-00-orientation/09-your-workstation.md) explains them, with the commands.

1. **Our own code first.** 51 of the 74 Rust packages here use nothing from outside. Packages from others are there for comparison, or for work that takes years.
2. **Old enough.** A new package is at least six months old, its version at least 14 days, and its code is public.
3. **Small packages only for comparison.** A package with fewer than 10,000 downloads in 90 days appears only in a crate whose name ends in `-ext`, and only after its source was searched for network access, started programs and build scripts.
4. **Exact versions.** Every Rust package has a `Cargo.lock` with checksums. The tested Python versions are listed in [`part-00-orientation/code/packages`](part-00-orientation/code/packages). A script with a package of its own has its lock file next to it, such as `vault.py.lock` in chapter 4.9.
5. **Checked before publishing.** Lock files with `cargo audit`, Python versions with the known problems that PyPI lists. Data that a script downloads are compared with a saved SHA-256.

## Known problems on December 23, 2026

| Package | Where | What it means here |
| --- | --- | --- |
| quick-xml 0.39.4 | Part II, `ch2_9`, through Polars | Slow or hungry on prepared answers of cloud storage; the programs read only local files |
| zip 0.6.6, zstd-safe 5.0.2 | Part II, `ch2_9`, in `Cargo.lock` | Belong to an optional part of Burn that is switched off, and are never built |
| LightGBM 4.7.0 (CVE-2026-92786) | 12.9 | A prepared model file can write outside its memory; never load a model file from a stranger |
| Pillow 13.0.0 (CVE-2026-137940) | 2.5 | A crash in `ImageMath`, which the programs do not use |
| perpetual 2.6.2 (RUSTSEC-2024-0451) | 12.9 | Concerns programs that call its module `histogram` directly; ours only trains models |

For the first four, there is no repaired version yet, or the package that brings them along does not allow it. The repaired perpetual 2.7.1 came out on December 22, 2026, and moves in when it is 14 days old.

## Versions from before these rules

The rules date from December 23, 2026. On that day, 42 of the 1,249 Rust versions in the lock files and 33 of the 172 Python versions in the lists were younger than 14 days. The new lines of the 42 Rust versions were searched for downloads, started programs and changed build scripts, and nothing suspicious was found. 20 of the 33 Python versions carry a signed proof on PyPI that the workflow of their own project uploaded them. All of them are 14 days old from January 6, 2027 on.

## Something looks wrong?

Do not run the program, and open an [issue](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai/issues). If the details could help an attacker, leave them out and say only that you found something.
