#!/bin/sh
# A program wants more and more memory. Two limits, and two ways to end. Needs Linux and the rights
# of root. Argument: Python.
try() { "$@" 2>&1; status=$?; echo; echo "exit status $status"; }

echo "At most 200 MiB of addresses (the kernel refuses to promise more):"
try prlimit --as=209715200 "$1" hungry.py

echo; echo "At most 100 MiB of real memory (the kernel has promised too much):"
if [ -d /sys/fs/cgroup/memory ]; then
    group=/sys/fs/cgroup/memory/rides; limit=memory.limit_in_bytes # the older control groups
else
    group=/sys/fs/cgroup/rides; limit=memory.max
fi
mkdir -p $group && echo 104857600 > $group/$limit
try sh -c "echo \$\$ > $group/cgroup.procs; exec $1 hungry.py"
dmesg | grep "Killed process" | tail -1 | sed 's/^\[ *[0-9.]*\] //; s/, UID.*//'
rmdir $group
