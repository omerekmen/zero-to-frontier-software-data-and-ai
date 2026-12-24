"""Starts Python three times, and asks for the same hashes."""

import subprocess
import sys

QUESTION = "print(hash('Ana') % 1000, hash(4711), {'umbrella', 'phone', 'hat', 'keys'})"

if __name__ == "__main__":
    for _ in range(3):
        subprocess.run([sys.executable, "-c", QUESTION], check=True)
