#!/bin/sh
# How often does a program ask the kernel before it has printed one line? strace writes down every
# request. Arguments: Python, and a folder for the results.
python=$1; out=$2; mkdir -p "$out"
rustc --edition 2024 -O -C panic=abort -C link-arg=-nostartfiles -C link-arg=-static \
    -C relocation-model=static -o "$out/bare" bare.rs
rustc --edition 2024 -O -o "$out/hello" hello.rs
echo "The program bare has $(stat -c %s "$out/bare") bytes. Everything that it asks for:"
(cd "$out" && env -i "$(command -v strace)" -o bare.txt ./bare > said.txt; cat bare.txt)
count() { name=$1; shift; strace -f -o "$out/calls.txt" "$@" > "$out/said.txt"
    printf '%-22s%5d requests, %s\n' "$name" "$(grep -c '(' "$out/calls.txt")" "$(cat "$out/said.txt")"; }
echo; echo "Requests until one line is printed:"
count "bare.rs" "$out/bare"
count "Rust" "$out/hello"
count "Python" "$python" -c "print(610, 'cents')"
count "Python with NumPy" "$python" -c "import numpy; print(610, 'cents')"
echo; echo "The most frequent ones of Python:"
strace -f -c -o "$out/table.txt" "$python" -c "print(610, 'cents')" > "$out/said.txt"
awk 'NR > 2 && $4 ~ /^[0-9]+$/ {print $4, $NF}' "$out/table.txt" | grep -v total | sort -rn | head -6
