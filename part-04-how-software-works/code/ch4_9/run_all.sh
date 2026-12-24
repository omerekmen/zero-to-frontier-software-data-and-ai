#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest, a folder for what the compiler writes, and
# two folders with the unpacked images of nginx and Caddy (the README of 4.8 says how).
# Needs Linux, Rust, uv, Chrome, curl, openssl, and the rights of the administrator.
python=$1; out=$2; nginx=$3; caddy=$4
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONPATH=../ch4_8 PYTHONDONTWRITEBYTECODE=1

(cd seal && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_lock.py | sed 's/ in .*//' > test_lock.out
for name in bits sha256 chacha curve sign check cafe careless handshake visit hello noise \
    watch wrong exercises; do
    "$python" $name.py > $name.out
done
"$python" servers.py "$nginx" "$caddy" > servers.out
uv run -q --python "$python" --locked vault.py > vault.out
sh tools.sh "$python" "$out/papers" > tools.out
for name in print_key same_key_twice unchecked; do # these three must fail
    rustc --edition 2024 --extern seal="$R/libseal.rlib" $name.rs -o "$out/$name" 2> $name.out
done

for round in 1 2 3 4; do
    for name in agree equal trips cost; do
        "$python" $name.py > runs/${name}_$round.txt
    done
    { "$python" speed.py "$R/speed"; "$R/speed"; } > runs/speed_$round.txt
done
for name in agree equal trips cost speed; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)
