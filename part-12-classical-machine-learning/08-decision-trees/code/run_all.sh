#!/bin/bash
# Four runs of each timed program, one after another so they do not compete for the CPU.
# Build both crates first (cargo build --release) and run python/export_for_rust.py.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/trees-rs runs/trees-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" > runs/log.txt
for r in 1 2 3 4; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2>&1)
  (cd trees-rs && ./target/release/trees-rs > ../runs/trees-rs/run$r.out 2>&1)
  (cd trees-ext && ./target/release/trees-ext > ../runs/trees-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
