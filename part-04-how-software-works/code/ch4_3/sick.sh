#!/bin/sh
# Four slow machines, seen with vmstat. Which illness has each of them? For Linux with two cores.
look() { # the last of four lines, and only the columns that matter here
    printf '%-34s' "$1"
    vmstat 1 4 | tail -1 | awk '{printf "%4d%4d%9d%9d%5d%5d%5d%5d\n", $1, $2, $9, $12, $13, $14, $15, $16}'
    kill $all 2> /dev/null; wait 2> /dev/null; all=""
}
printf '%-34s%4s%4s%9s%9s%5s%5s%5s%5s\n' "" r b bi cs us sy id wa

for i in 1 2 3 4 5 6; do sh -c 'while :; do :; done' & all="$all $!"; done
look "A: six programs calculate"
for i in 1 2; do dd if=/dev/zero of=/dev/null bs=1 2> /dev/null & all="$all $!"; done
look "B: two programs copy byte by byte"
dd if=/dev/zero of=big.tmp bs=1M count=512 2> /dev/null; sync
for i in 1 2 3; do dd if=big.tmp of=/dev/null bs=4k iflag=direct 2> /dev/null & all="$all $!"; done
look "C: three programs read the disk"
rm big.tmp
for i in 1 2 3; do sleep 60 & all="$all $!"; done
look "D: three programs wait for others"
