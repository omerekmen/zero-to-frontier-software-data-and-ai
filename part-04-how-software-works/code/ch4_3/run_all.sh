#!/bin/sh
# Runs everything: once what does not depend on the clock, then four rounds of the programs with
# times. Arguments: Python 3.15 with NumPy, and a folder for what the compiler writes. Needs Linux,
# the rights of root, strace, lsof and vmstat, 6 GB of memory and 1 GB on the disk.
python=$1; out=$2; mkdir -p "$out"; export CARGO_TARGET_DIR="$out/target"
unset MALLOC_MMAP_THRESHOLD_ MALLOC_TRIM_THRESHOLD_ # as on an ordinary Linux
(cd system && cargo build -q --release --locked \
    && cargo test --release --locked 2> /dev/null | grep "^test tests" > tests.out)
R="$out/target/release"
"$python" shell.py < shell.txt > shell.out 2>&1
for name in share address files schedule fair replace exercises; do
    "$python" $name.py > $name.out
done
sh calls.sh "$python" "$out/calls" > calls.out
sh killed.sh "$python" > killed.out 2>&1
sh sick.sh > sick.out
"$R/lend" > lend.out
for round in 1 2 3 4; do
    taskset -c 0 "$R/costs" > runs/costs_$round.txt
    "$R/pages" > runs/pages_$round.txt
    for way in direct buffer large; do "$R/buffer" $way; done > runs/buffer_$round.txt
    "$R/durable" > runs/durable_$round.txt
    sh cold.sh "$R" > runs/cold_$round.txt
    sh turns.sh "$R" runs > runs/turns_$round.txt
    sh late.sh "$R" > runs/late_$round.txt
    sh quota.sh "$R" > runs/quota_$round.txt
    "$R/crowd" > runs/crowd_$round.txt
    "$python" fork.py > runs/fork_$round.txt
    "$python" walls.py > runs/walls_$round.txt
done
for name in costs pages buffer durable cold turns late quota crowd fork walls; do
    cp runs/${name}_4.txt $name.out
done
(cd runs && "$python" ranges.py > ranges.txt)
