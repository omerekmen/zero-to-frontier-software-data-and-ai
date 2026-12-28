#!/usr/bin/env python3
"""Runs before every change of a file. Exit code 2 means: no, and what we print is the reason."""

import json
import os
import sys
from pathlib import Path

CLOSED = {
    "nights": "The recorded nights show what the old program really did. Only Oscar may change them."
}


def main() -> int:
    wish = json.load(sys.stdin)
    house = Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()
    file = (house / wish["tool_input"]["file_path"]).resolve()
    room = file.relative_to(house).parts[0] if file.is_relative_to(house) else ""
    if room in CLOSED:
        print(CLOSED[room], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
