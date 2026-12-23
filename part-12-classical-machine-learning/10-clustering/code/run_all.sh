#!/bin/bash
# Four runs of each timed program, one after another so that they do not compete for the CPU.
# Build both crates first (cargo build --release) and run python/export_for_rust.py.
# PYTHON is the interpreter for timings.py, PYTHON314 the one that has hdbscan.
set -e
cd "$(dirname "$0")"
mkdir -p runs/timings runs/hdbscan runs/clusters-rs runs/clusters-ext
date -u +"start %Y-%m-%dT%H:%M:%SZ" > runs/log.txt
for r in 1 2 3 4; do
  (cd python && "${PYTHON:-python3}" timings.py > ../runs/timings/run$r.out 2>&1)
  (cd python && "${PYTHON314:-python3.14}" hdbscan_libraries.py > ../runs/hdbscan/run$r.out 2>&1)
  (cd clusters-rs && ./target/release/clusters-rs > ../runs/clusters-rs/run$r.out 2>&1)
  (cd clusters-ext && ./target/release/clusters-ext > ../runs/clusters-ext/run$r.out 2>&1)
  date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
