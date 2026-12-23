#!/bin/bash
# Four runs of each timed program, one after another so that they do not compete for the CPU.
# Build both crates first (cargo build --release) and run python/export_for_rust.py.
# ROUNDS="2 3" repeats single rounds.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/before_a_model runs/reduce-rs runs/reduce-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
for r in ${ROUNDS:-1 2 3 4}; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2>&1)
  (cd python && "${PYTHON:-python3}" before_a_model.py > ../runs/before_a_model/run$r.out 2>&1)
  (cd reduce-rs && ./target/release/reduce-rs > ../runs/reduce-rs/run$r.out 2>&1)
  (cd reduce-ext && ./target/release/reduce-ext > ../runs/reduce-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
