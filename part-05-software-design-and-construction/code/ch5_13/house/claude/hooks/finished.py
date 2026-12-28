#!/usr/bin/env python3
"""Runs whenever the assistant says that it has finished. If something is red, it has to go on."""

import os
import subprocess
import sys

CHECKS = (["pytest", "-q"], ["mypy", "--strict", "."])


def main() -> int:
    for check in CHECKS:
        done = subprocess.run(
            [sys.executable, "-m", *check],
            cwd=os.environ["CLAUDE_PROJECT_DIR"],
            check=False,
            capture_output=True,
            text=True,
        )
        if done.returncode:
            print(
                f"Not yet. {' '.join(check)} says:\n{done.stdout[-1500:]}",
                file=sys.stderr,
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
