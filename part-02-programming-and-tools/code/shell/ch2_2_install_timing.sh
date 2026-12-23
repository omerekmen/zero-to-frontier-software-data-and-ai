#!/usr/bin/env bash
# Chapter 2.2: time a fresh install of NumPy and pandas with pip and with uv,
# caches off, four runs each. Usage: bash ch2_2_install_timing.sh
set -euo pipefail
PY=${PY:-python3.15}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

seconds() { python3 -c "import time; print(time.perf_counter())"; }

echo "$($PY --version), $("$PY" -m pip --version | cut -d' ' -f1-2), $(uv --version)"
for run in 1 2 3 4; do
    "$PY" -m venv "$work/pip$run"
    t0=$(seconds)
    "$work/pip$run/bin/python" -m pip install --quiet --no-cache-dir numpy pandas
    t1=$(seconds)

    uv venv --quiet --python "$PY" "$work/uv$run"
    t2=$(seconds)
    uv pip install --quiet --no-cache --python "$work/uv$run/bin/python" numpy pandas
    t3=$(seconds)

    python3 -c "print(f'run $run: pip {$t1 - $t0:.2f} s, uv {$t3 - $t2:.2f} s')"
done
