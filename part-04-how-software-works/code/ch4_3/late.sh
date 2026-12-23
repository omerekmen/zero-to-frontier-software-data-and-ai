#!/bin/sh
# A program sleeps for 1 ms, 2,000 times, on one core: alone, next to two busy programs, and with
# more and more rights. Argument: the folder with the programs.
alone() { printf '%-34s%s\n' "$1" "$(taskset -c 0 $2 "$late")"; }
late=$1/late
alone "alone" ""
for i in 1 2; do taskset -c 0 sh -c 'while :; do :; done' & all="$all $!"; done
alone "next to two busy programs" ""
renice -n 19 $all > /dev/null
alone "the busy ones are nice (19)" ""
renice -n 0 $all > /dev/null
alone "with real-time priority" "chrt -f 50"
kill $all; wait 2> /dev/null
