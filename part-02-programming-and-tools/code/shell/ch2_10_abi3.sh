#!/usr/bin/env bash
# Chapter 2.10: install the one abi3 wheel into several Python versions and call it from each.
# Needs uv; run from rust/ch2_10 after `maturin build --release -o dist`.
set -u
wheel=$(ls dist/ridekit-*.whl)
echo "wheel: $(basename "$wheel")"
for py in 3.11 3.12 3.13 3.14 3.15 3.15t; do
    dir=$(mktemp -d)
    uv venv -q --python "$py" "$dir/venv" 2>/dev/null || { echo "$py: no interpreter"; continue; }
    if uv pip install -q --python "$dir/venv/bin/python" "$wheel" 2>"$dir/err"; then
        "$dir/venv/bin/python" -c '
import sys, numpy as np, ridekit
fare = ridekit.fare("Madrid", 10.0)
ema = ridekit.ema(np.array([10.0, 20.0]), 0.5).tolist()
print(f"{sys.version.split()[0]:<8} fare {fare}, ema {ema}, numpy {np.__version__}")'
    else
        echo "$py: install refused: $(grep -m1 -iE "not compatible|no matching|unsupported|can.t be installed|hint" "$dir/err" | sed 's/^ *//')"
    fi
    rm -rf "$dir"
done
