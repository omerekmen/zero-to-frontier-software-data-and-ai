"""What does a real backend look like, and what do its people do all year?

We ask the one that answers `cargo publish`: https://github.com/rust-lang/crates.io

    python -I measure.py CLONE     read a clone, and save what we have found
    python measure.py              show what was saved
"""

import json
import re
import subprocess
import sys
import tomllib
from collections import Counter
from pathlib import Path

SAVED = Path(__file__).with_name("crates_io.json")
FROM, TO = "2025-12-28T00:00:00Z", "2026-12-28T00:00:00Z"
AREAS = {
    "tests": r"(^|/)tests?(/|\.rs$)|\.test\.|\.snap$|^e2e/|__snapshots__|/test_|_test",
    "helper crates": r"^crates/(?!crates_io_database/|crates_io_worker/)",
    "doors: who may do what": r"^src/(controllers|middleware|router|auth|rate_limiter)",
    "work for later": r"^src/worker|^crates/crates_io_worker",
    "database": r"^migrations/|^crates/crates_io_database/",
    "packages of others": r"(^|/)(Cargo\.toml|Cargo\.lock|package\.json|pnpm-lock\.yaml)$",
    "pages for the browser": r"^svelte/|^packages/|^public/",
    "watching": r"metrics|otel|sentry|log_request|tracing",
    "documents": r"\.md$",
}


def count(clone: Path) -> dict[str, int]:
    """How big is it?"""
    rust = {
        path: path.read_text()
        for top in ("src", "crates")
        for path in clone.glob(f"{top}/**/*.rs")
    }
    text = "\n".join(rust.values())
    router = (clone / "src/router.rs").read_text()
    routes = re.findall(r"routes!\(([^)]*)\)", router)
    jobs = "".join(
        body for path, body in rust.items() if "src/worker/jobs" in path.as_posix()
    )
    schema = (clone / "crates/crates_io_database/src/schema.rs").read_text()
    return {
        "lines of Rust": sum(len(body.splitlines()) for body in rust.values()),
        "crates of its own": len(list(clone.glob("crates/*/Cargo.toml"))) + 1,
        "packages of others and its own": (clone / "Cargo.lock")
        .read_text()
        .count("[[package]]"),
        "wishes that it knows": sum(
            len(re.findall(r"\w+::\w+(?=\s*(?:,|$))", one)) for one in routes
        ),
        "kinds of work for later": jobs.count("const JOB_NAME"),
        "tables": schema.count("table! {"),
        "changes of the tables so far": len(list((clone / "migrations").iterdir())),
        "tests": len(re.findall(r"#\[(?:tokio::)?test\b", text)),
    }


def shape(clone: Path) -> dict[str, list[str]]:
    """Which crate of its own needs which others?"""
    files = [clone / "Cargo.toml", *sorted(clone.glob("crates/*/Cargo.toml"))]
    read = [tomllib.loads(path.read_text()) for path in files]
    own = {one["package"]["name"] for one in read}
    return {
        one["package"]["name"]: sorted(own & one["dependencies"].keys()) for one in read
    }


def year(clone: Path) -> dict[str, int]:
    """Which parts did the changes of one year touch? One change can touch many."""
    what = [
        "--no-merges",
        f"--since={FROM}",
        f"--until={TO}",
        "--format=%x00%an",
        "--name-only",
    ]
    log = subprocess.run(
        ["git", "-C", str(clone), "log", *what],
        check=True,
        capture_output=True,
        text=True,
    )
    touched = Counter(
        {"by programs": 0, "by people": 0, "by people, in the backend": 0}
    )
    for change in log.stdout.split("\0")[1:]:
        who, *files = change.split("\n")
        if "[bot]" in who:
            touched["by programs"] += 1
            continue
        touched["by people"] += 1
        if any(name.startswith(("src/", "crates/", "migrations/")) for name in files):
            touched["by people, in the backend"] += 1
            touched.update(
                area
                for area, r in AREAS.items()
                if any(re.search(r, name) for name in files)
            )
    return dict(touched)


def main() -> None:
    """Measure, if there is a clone, and show the result."""
    if len(sys.argv) > 1:
        clone = Path(sys.argv[1])
        head = ["git", "-C", str(clone), "log", "-1", "--format=%H %cs"]
        commit = subprocess.run(
            head, check=True, capture_output=True, text=True
        ).stdout.strip()
        found = {
            "commit": commit,
            "size": count(clone),
            "needs": shape(clone),
            "year": year(clone),
        }
        SAVED.write_text(json.dumps(found, indent=1) + "\n")
    found = json.loads(SAVED.read_text())
    print(f"rust-lang/crates.io, {found['commit']}\n")
    for name, number in found["size"].items():
        print(f"{number:9,}  {name}")

    needs = found["needs"]
    main_needs = len(needs.pop("crates_io"))
    alone = [name for name, others in needs.items() if not others]
    used = Counter(other for others in needs.values() for other in others)
    print(f"\nThe main crate needs {main_needs} of the {len(needs)} others.")
    print(f"{len(alone)} of these {len(needs)} need none of the others.")
    print(
        "Most often needed:",
        ", ".join(f"{name} ({n})" for name, n in used.most_common(3)),
    )

    print(f"\nChanges from {FROM[:10]} to {TO[:10]}:")
    everything = found["year"]
    backend = everything["by people, in the backend"]
    for name in ("by programs", "by people", "by people, in the backend"):
        print(f"{everything.pop(name):9,}  {name}")
    print("\nOf 100 changes in the backend, so many touched:")
    for name, number in sorted(everything.items(), key=lambda pair: -pair[1]):
        print(f"{100 * number / backend:9.0f}  {name}")


if __name__ == "__main__":
    main()
