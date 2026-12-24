#!/bin/sh
# Runs everything and writes the outputs next to the programs.
# Usage: sh run_all.sh PYTHON OUT
#   PYTHON  a Python 3.15 with pytest 9.2.0 and mypy
#   OUT     a folder for what the compilers write
set -e
PY=$1
OUT=$2
HERE=$(cd "$(dirname "$0")" && pwd)
export PYTHONDONTWRITEBYTECODE=1
export CARGO_TARGET_DIR="$OUT/target"
mkdir -p "$OUT"
cd "$HERE"

for name in forgotten lab family wallet small one_for_all cut together wait exercises; do
    "$PY" $name.py > $name.out
done
grep -nE '^[A-Z_]+ = .*6$' pages/*.py > search.out
"$PY" -m exam.shelves > exam/shelves.out
"$PY" -m exam.phones > exam/phones.out
"$PY" arrows.py pages parts encodings xml idlelib _pytest asyncio multiprocessing > arrows.out
"$PY" -m pytest -q -p no:cacheprovider test_principles.py | sed 's/ in .*//' > test_principles.out

# These are refused, and this is their purpose.
cd refused
"$PY" -m mypy --strict --cache-dir "$OUT/mypy" plugs.py > plugs.out || true
for name in pocket half_a_plug stranger; do
    rustc --edition 2024 -o "$OUT/$name" $name.rs 2> $name.out || true
done
(cd circle && cargo check 2>&1 || true) | sed "s|$HERE/refused/||g" > circle.out

cd "$HERE/flat"
cargo test --quiet 2>&1 | grep "^test result: ok. [1-9]" | sed 's/; finished.*//' > tests.out
cargo run --quiet --bin exam > exam.out
(cargo run --quiet --bin liar 2>&1 || true) | sed 's/ ([0-9]*) panicked at .*/ panicked/' > liar.out
