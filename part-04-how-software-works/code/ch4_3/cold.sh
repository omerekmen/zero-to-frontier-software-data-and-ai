#!/bin/sh
# Reads the same file twice: first from the disk, then from the memory. Needs Linux and the rights of
# root, because it empties the page cache. Argument: the folder with the programs.
dd if=/dev/urandom of=big.tmp bs=1M count=256 2> /dev/null; sync
echo 3 > /proc/sys/vm/drop_caches
echo "first time:  $("$1/cold" big.tmp)"
echo "second time: $("$1/cold" big.tmp)"
rm big.tmp
