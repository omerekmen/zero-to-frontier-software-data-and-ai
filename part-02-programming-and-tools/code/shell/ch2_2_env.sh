#!/usr/bin/env bash
# Chapter 2.2: a reproducible project with uv, from nothing to a locked environment.
set -euo pipefail
cd "$(mktemp -d)"
show() { echo "\$ $1"; eval "$1"; echo; }

show 'uv init --quiet --app --no-readme tempfit'
cd tempfit
show 'uv add --quiet "numpy>=2.5"'
show 'cat pyproject.toml'
show 'ls -A'
show 'head -8 uv.lock'
show 'uv run python -c "import numpy, sys; print(sys.version.split()[0], numpy.__version__)"'
show 'uv sync --locked'
show 'uv export --quiet --no-hashes --format requirements-txt'
