#!/bin/bash
# Four runs of each timed program, one after another so they do not compete for the CPU.
# Build both crates first (cargo build --release) and run python/export_for_rust.py.
# PYTHON is the interpreter for timings.py, PYTHON314 the one that has CatBoost.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/catboost runs/ensembles-rs runs/ensembles-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" > runs/log.txt
for r in 1 2 3 4; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2>&1)
  (cd python && "${PYTHON314:-python3.14}" timings.py catboost > ../runs/catboost/run$r.out 2>&1)
  (cd ensembles-rs && ./target/release/ensembles-rs > ../runs/ensembles-rs/run$r.out 2>&1)
  (cd ensembles-ext && ./target/release/ensembles-ext > ../runs/ensembles-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
