#!/usr/bin/env bash
# Chapter 2.2: build the tinyfit package into a wheel, install it elsewhere, and run it.
set -euo pipefail
src="$(cd "$(dirname "$0")/../python/tinyfit" && pwd)"
work="$(mktemp -d)"
cp -r "$src" "$work/tinyfit"
cd "$work/tinyfit"
show() { echo "\$ $1"; eval "$1"; echo; }

show 'find . -type f | sort'
show 'uv build --quiet && ls dist'
show 'python3 -m zipfile -l dist/tinyfit-0.1.0-py3-none-any.whl'
show 'uv build --quiet --wheel --out-dir dist2 && sha256sum dist/*.whl dist2/*.whl | cut -c1-16'
show 'uv run --quiet --group dev pytest -q'
cd "$work"
show 'uv venv --quiet fresh && VIRTUAL_ENV=fresh uv pip install --quiet tinyfit/dist/tinyfit-0.1.0-py3-none-any.whl'
show 'fresh/bin/tinyfit 0,32 100,212 37,98.6'
show 'fresh/bin/python -c "import tinyfit; print(tinyfit.__version__, tinyfit.fit_line([0, 1], [1, 3]))"'
show 'fresh/bin/tinyfit 5,1 || echo "exit code $?"'
