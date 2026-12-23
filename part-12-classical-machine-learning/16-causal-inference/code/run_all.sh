#!/bin/bash
# Runs every script once and saves its output, then four rounds of the timed programs, one
# after another so that they do not compete for the CPU. PYTHON is Python 3.15.
# STEPS="python" or STEPS="timings" runs one half; ROUNDS="2 3" repeats single rounds.
set -e
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}
SCRIPTS="first_picture worked_example checks which_columns email_test less_noise wrong_unit
  peeking winners marketplace programme smoking natural_experiments who_gets_it policy
  subgroups same_numbers two_chances exercises_check for_rust"
if [[ "${STEPS:-python timings}" == *python* ]]; then
  for script in ${ONLY:-$SCRIPTS}; do
    (cd python && "$PYTHON" "$script.py" > "$script.out" 2> "$script.err")
    echo "$script done"
  done
fi
if [[ "${STEPS:-python timings}" == *timings* ]]; then
  (cd causal-rs && cargo build --release --quiet)
  mkdir -p runs/timings runs/causal-rs
  date -u +"start %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
  for r in ${ROUNDS:-1 2 3 4}; do
    (cd python && "$PYTHON" timings.py > ../runs/timings/run$r.out 2> ../runs/timings/run$r.err)
    (cd causal-rs && ./target/release/causal-rs > ../runs/causal-rs/run$r.out)
    date -u +"run $r done %Y-%m-%dT%H:%M:%SZ" >> runs/log.txt
  done
fi
