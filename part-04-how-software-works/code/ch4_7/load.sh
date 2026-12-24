#!/bin/sh
# How many questions can one server answer? Arguments: Python 3.15 and the folder of Rust.
"$2/serve" 127.0.0.9:5300 > /dev/null &
quick=$!
"$1" crowd.py > /dev/null &
slow=$!
sleep 6
for round in 1 2 3 4; do
    {
        echo "Rust, a million names: $("$2/load" 127.0.0.9:5300 1000000 3)"
        echo "Python, 100000 names:  $("$2/load" 127.0.0.9:5301 100000 3)"
    } > runs/load_$round.txt
done
for server in $quick $slow; do
    awk '/VmRSS/ { printf "%.0f MB of memory\n", $2 / 1000 }' /proc/$server/status
done > memory.out
kill $quick $slow
