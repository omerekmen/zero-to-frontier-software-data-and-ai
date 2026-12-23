#!/bin/bash
# Second set of runs, after run_all.sh:
#  - knnnb-rs built for this machine's CPU (AVX2, AVX-512 and FMA allowed); the default
#    build targets any x86-64 CPU, which means SSE2 vectors only;
#  - knnnb-ext, which gained the matrix-product brute force after the first set.
# Four rounds, one program after another so they do not compete for the CPU.
set -e
cd "$(dirname "$0")"
(cd knnnb-rs && RUSTFLAGS="-C target-cpu=native" CARGO_TARGET_DIR=target-native cargo build --release)
(cd knnnb-ext && cargo build --release)
mkdir -p runs/knnnb-rs-native runs/knnnb-ext
date -u +"second set start %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
for r in 1 2 3 4; do
  (cd knnnb-rs && ./target-native/release/knnnb-rs > ../runs/knnnb-rs-native/run$r.out 2>&1)
  (cd knnnb-ext && ./target/release/knnnb-ext > ../runs/knnnb-ext/run$r.out 2>&1)
  date -u +"second set run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
done
