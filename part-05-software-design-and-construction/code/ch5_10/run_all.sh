#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the times.
# Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler. It needs Rust, too.
# The numbers about the two real doors come from real/fetch.sh, and are not fetched again here.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

for name in old_phones scroll talk lost contract oscar wire graph one_screen versions real regrets \
    exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd promise
cargo build -q --release
"$out/target/release/phone" > phone.out
cargo test --release 2> /dev/null | grep "^test .*ok$" | sort > tests.out
cd ../refused # they are refused, and this is their purpose
for name in no_plan by_hand; do
    rustc --edition 2024 $name.rs --extern rides_api="$out/target/release/librides_api.rlib" \
        -o "$out/$name" 2> $name.out
done
cd ..

for round in 1 2 3 4; do
    "$python" scroll.py times > runs/scroll_$round.txt
done
