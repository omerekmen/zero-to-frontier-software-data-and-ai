"""Opens the evening of chapter 6.4 in a database of our own, and starts a program in front of it.

    ... python evening.py cargo run --release --example price

The program finds the whole address of the database in `SHELF`. Afterwards, everything is gone."""

import os
import subprocess
import sys

from homes import shelves

if __name__ == "__main__":
    with shelves() as new:
        told = os.environ | {"SHELF": new()}
        sys.exit(subprocess.run(sys.argv[1:], env=told, check=False).returncode)
