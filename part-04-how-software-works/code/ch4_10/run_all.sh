#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs
# with times. Arguments: Python 3.15 with pytest, a folder for what the compiler writes, and
# two folders with the unpacked images of nginx and Caddy (the README of 4.8 says how).
# Needs Linux, Rust, the program ss, and the rights of the administrator.
python=$1; out=$2; nginx=$3; caddy=$4
mkdir -p "$out" runs
export CARGO_TARGET_DIR="$out/target" PYTHONPATH=../ch4_8 PYTHONDONTWRITEBYTECODE=1

(cd server && cargo build -q --release --locked &&
    cargo test --release --locked 2> /dev/null | grep "::" | sort > tests.out)
R="$out/target/release"
"$python" -m pytest -q -p no:cacheprovider test_front.py | sed 's/ in .*//' > test_front.out
for name in in_front houses whom contract exercises; do
    "$python" $name.py > $name.out
done
"$python" waiting.py "$R" > waiting.out
sh ask.sh "$R" > ask.out
"$python" fronts.py "$nginx" "$caddy" > fronts.out
"$python" one_slow.py "$nginx" > one_slow.out
"$python" strict.py "$R" "$nginx" "$caddy" > strict.out

for round in 1 2 3 4; do
    "$python" designs.py "$R" > runs/designs_$round.txt
    "$python" watch.py > runs/watch_$round.txt
    "$python" busy.py "$R" > runs/busy_$round.txt
    "$python" slow.py "$R" "$nginx" > runs/slow_$round.txt
    "$python" restart.py > runs/restart_$round.txt
    "$R/curve" > runs/curve_$round.txt
    "$R/honest" honest.csv > runs/honest_$round.txt
    "$R/drip" > runs/drip_$round.txt
done
for name in designs watch busy slow restart curve honest drip; do
    cp runs/${name}_1.txt $name.out # the chapter shows the first round
done
(cd runs && "$python" ranges.py > ranges.txt)

# The answers of the exercises 11 and 12.
rustc --edition 2024 -O exercise_11.rs -o "$out/exercise_11"
"$out/exercise_11" 0 951782400 1798117932 > exercise_11.out
patched=$(mktemp -d "$out/patched.XXXXXX") && mkdir "$patched/ch4_10" &&
    cp -r server "$patched/ch4_10/" && cp -r ../ch4_5 ../ch4_8 "$patched/"
(cd "$patched/ch4_10/server" && patch -s -p0 < "$OLDPWD/exercise_12.patch" &&
    CARGO_TARGET_DIR="$patched/target" cargo run -q --release --bin drip) > exercise_12.out
