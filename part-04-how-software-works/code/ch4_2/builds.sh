#!/bin/sh
# One small program, built in five ways: how large is it? Then: how long do programs need to start?
# Arguments: Python with NumPy, and a folder for the results.
python=$1; out=$2; mkdir -p "$out"
build() { name=$1; shift; rustc --edition 2024 "$@" -o "$out/$name" hello.rs; }
build debug
build release -O
build cargo -O -C strip=debuginfo # this is what cargo build --release does
build stripped -O -C strip=symbols
build smallest -C opt-level=z -C lto=fat -C codegen-units=1 -C panic=abort -C strip=symbols
for name in debug release cargo stripped smallest; do
    printf '%-10s%8d KiB\n' $name $(($(stat -c %s "$out/$name") / 1024))
done
"$python" start.py "$out/cargo"
