#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs with
# times. Arguments: Python 3.15 with pytest 9.2.0, and a folder for the compiler. It needs Rust,
# too, and the chapter 5.7 must stand next to this one (the Friday in cold.py).
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

for name in half_open chain train cold attach fence fridge houses exercises; do
    "$python" $name.py > $name.out
done
"$python" -m pytest -q -p no:cacheprovider | sed 's/ in .*//' > tests.out

cd village
cargo build -q --release
cargo test --release 2> /dev/null | grep "^test .*ok$" | sort > tests.out
cd ../refused # it is refused, and this is its purpose
rustc --edition 2024 moved_out.rs -o "$out/moved_out" 2> moved_out.out
cd ..

for round in 1 2 3 4; do
    "$python" border.py > runs/border_$round.txt
    "$python" cold.py times > runs/cold_$round.txt
    "$out/target/release/village" > runs/village_$round.txt
done
