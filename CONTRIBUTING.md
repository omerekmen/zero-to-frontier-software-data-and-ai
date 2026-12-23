# Questions, mistakes and ideas

Thank you for reading closely. Every report makes the guide better.

- **You found a mistake, or something is not clear?** Open an [issue](https://github.com/omerekmen/zero-to-frontier-software-data-and-ai/issues). Name the chapter and the sentence, the formula or the file. For a number that you cannot reproduce, add your versions of Python or Rust and the output that you got.
- **You want to change something yourself?** A small pull request is welcome: a typo, a wrong number, a broken link, a bug in a program. Please open an issue first if it is more than that.

**How changes get in.** The chapters are written in Claude Docs, and the pages in this repository are made from them. So a change to a page is made in the original first, and comes back here with the next update. Your pull request may therefore be closed although its change was accepted.

**For code.** The programs use the versions in [`part-00-orientation/code/packages`](part-00-orientation/code/packages) and Rust 1.100. Please check new Python code with `ruff format`, `ruff check` and `mypy`, and new Rust code with `cargo fmt`, `cargo clippy -- -D warnings` and `cargo test`. New packages follow the rules in [SECURITY.md](SECURITY.md).

With a contribution you agree that it is published under the licences of this repository: text and pictures under [CC BY-NC-SA 4.0](LICENSE), code under [MIT](LICENSE-CODE).
