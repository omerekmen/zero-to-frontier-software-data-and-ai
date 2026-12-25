#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of what does.
# Arguments: Python 3.15 with pytest 9.2.0 and mypy, and a folder for the compiler.
# It needs Git and Rust, too, and the chapters 5.3 and 5.5 must stand next to this one.
python=$1; out=$2
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONDONTWRITEBYTECODE=1

"$python" record.py > record.out
"$python" rename.py cellar/night.py go p=folder d=accounts f=file l=line x=ride b=fee \
    k=driver m=money t=total s=text g=debts > steps/step_1.py 2> rename.out
for name in look net equal walk cost stairs attic hunt hotspots leaving clash stepsize both \
    alike careful exercises; do
    "$python" $name.py > $name.out
done
"$python" red/again.py > red/again.out # red on purpose
"$python" -m pytest -q -p no:cacheprovider test_refactoring.py | sed 's/ in .*//' \
    > test_refactoring.out

cd refused # both of them, and this is their purpose
"$python" -m mypy --strict --cache-dir "$out/mypy" electric.py > electric_py.out
rustc --edition 2024 electric.rs -o "$out/electric" 2> electric_rs.out
cd ../night
cargo build -q --release --locked
cargo test --release --locked 2> /dev/null | grep "^test .*ok$" | sort > tests.out
"$out/target/release/play" > play.out 2> /dev/null
cd ..

for round in 1 2 3 4; do
    "$python" times.py > runs/times_$round.txt
    "$out/target/release/play" 2>> runs/times_$round.txt > /dev/null
done
(cd runs && "$python" ranges.py > ranges.txt)
