#!/usr/bin/env bash
# Chapter 2.9: run the Python and Rust tokenizer programs in turn, so that both
# see the same machine conditions, and print train time and encode_batch time.
# Run from part2/ after building the Rust package (cargo build --release in rust/ch2_9).
set -euo pipefail
PY=${PY:-python}
here=$(pwd)
train() { grep -o 'in [0-9.]* s' | head -1 | tr -d 'in s'; }
enc() { grep -o 'in [0-9]* ms' | tr -d 'in ms'; }

echo "Eight alternating runs: python ch2_9_tokenizers.py, then target/release/tokenize (train time | encode_batch best of 3)"
for i in 1 2 3 4 5 6 7 8; do
  py=$(cd "$here/python" && "$PY" ch2_9_tokenizers.py)
  rs=$(cd "$here/rust/ch2_9" && ./target/release/tokenize)
  echo "$i py $(echo "$py" | train) s in $(echo "$py" | enc) ms | rs $(echo "$rs" | train) s in $(echo "$rs" | enc) ms"
done

echo "With TOKENIZERS_PARALLELISM=false (one thread), encode_batch, four alternating runs:"
for i in 1 2 3 4; do
  py=$(cd "$here/python" && TOKENIZERS_PARALLELISM=false "$PY" ch2_9_tokenizers.py)
  rs=$(cd "$here/rust/ch2_9" && TOKENIZERS_PARALLELISM=false ./target/release/tokenize)
  echo "python $(echo "$py" | enc) ms rust $(echo "$rs" | enc) ms"
done
