#!/bin/sh
# Runs everything. Nothing here depends on the clock, so every output must stay the same.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler. It needs Rust, too,
# and the chapter 5.6 must stand next to this one.
python=$1; out=$2
mkdir -p "$out"
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

"$python" dice.py
for name in friday empty shop names replay share wish aloud words islands seat shelf crowd \
    moment guard interpreter exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd refused # all three of them, and this is their purpose
for name in numbers two_hands news; do
    rustc --edition 2024 $name.rs -o "$out/$name" 2> $name.out
done
cd ../rides
cargo build -q --release --locked
cargo test --release --locked 2> /dev/null | grep "^test .*ok$" | sort > tests.out
"$out/target/release/friday" > friday.out
