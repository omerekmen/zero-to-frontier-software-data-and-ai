#!/bin/bash
# Four runs of each timed program, one after another so they do not compete for the CPU.
# Build both crates first (cargo build --release) and run python/export_for_rust.py.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/svm-rs runs/svm-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" > runs/log.txt
for r in 1 2 3 4; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2>&1)
  (cd svm-rs && ./target/release/svm-rs > ../runs/svm-rs/run$r.out 2>&1)
  (cd svm-ext && ./target/release/svm-ext > ../runs/svm-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
