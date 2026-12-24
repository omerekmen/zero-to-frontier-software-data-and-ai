#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest, a folder for what the compiler writes, and
# two folders with the unpacked images of nginx and Caddy (the README says how).
# Needs Linux, Rust, Chrome, curl, openssl, and the rights of the administrator.
# Takes about 35 minutes, most of them for versions.py.
python=$1; out=$2; nginx=$3; caddy=$4
mkdir -p "$out" runs; export CARGO_TARGET_DIR="$out/target"

(cd letters && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_web.py | sed 's/ in .*//' > test_web.out
for name in by_hand first_question ticket memory shared patience conversation foreign \
    guard twice moved travel ranges once exercises city; do
    "$python" $name.py > $name.out
done
sh tools.sh "$python" > tools.out
for name in too_late after_the_end wrong_name; do # these three must fail
    rustc --edition 2024 --extern letters="$R/libletters.rlib" $name.rs -o "$out/$name" \
        2> $name.out
done

for round in 1 2 3 4; do
    for name in waterfall again blocking smaller; do
        "$python" $name.py > runs/${name}_$round.txt
        [ $name-$round = waterfall-1 ] && cp waterfall.csv runs/waterfall.csv
    done
    { "$python" speed.py first_question.out; "$R/speed" first_question.out; } \
        > runs/speed_$round.txt
    "$python" versions.py "$nginx" "$caddy" > runs/versions_$round.txt
    cp versions.csv runs/versions_$round.csv
done
mv runs/waterfall.csv waterfall.csv
rm versions.csv
for name in waterfall again blocking smaller speed versions; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
