#!/bin/sh
# Looks into a program that does not move any more. Usage: ./stuck.sh PYTHON
"$1" swap.py &
sleep 2
"$1" -m profiling.sampling dump --all-threads $! |
    grep --no-group-separator --after-context 1 '^Stack\|"swap.py"' |
    grep --invert-match /lib/python
wait
