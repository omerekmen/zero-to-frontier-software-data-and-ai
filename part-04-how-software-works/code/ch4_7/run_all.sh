#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest, and a folder for what the compiler writes.
# Needs Linux, Rust, dig (bind9-dnsutils), strace, and the rights of the administrator.
# Takes about two minutes.
python=$1; out=$2; mkdir -p "$out" runs; export CARGO_TARGET_DIR="$out/target"

"$python" samples.py > samples.out
(cd names && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_names.py | sed 's/ in .*//' > test_names.out
for name in by_hand sites inside thirteen large ttl rent too_early watch lookalike exercises; do
    "$python" $name.py > $name.out
done
"$python" check_zone.py zones/broken.zone zones/company.zone > check_zone.out
"$R/damage" > damage.out 2> /dev/null
rustc --edition 2024 --extern names="$R/libnames.rlib" refused.rs -o "$out/refused" \
    2> refused.out # this one must fail

"$python" exercise_10.py > exercise_10_before.out
rm -rf "$out/exercise" && mkdir "$out/exercise" && cp -r ./*.py zones "$out/exercise"
(cd "$out/exercise" && patch -s -p0 < "$OLDPWD/exercise_10.patch" &&
    "$python" exercise_10.py) > exercise_10.out

for round in 1 2 3 4; do
    "$python" walk.py > runs/walk_$round.txt
    sh tools.sh "$python" | grep -v WHEN > runs/tools_$round.txt
    { "$python" speed.py; "$R/speed"; } > runs/speed_$round.txt
done
sh ask.sh "$python" > ask.out
sh load.sh "$python" "$R"
for name in walk tools speed load; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
