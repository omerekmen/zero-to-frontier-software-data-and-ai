#!/bin/sh
# 200 requests, each with 10 ms of work: first without a limit, then with half a core. Needs Linux
# and the rights of root. Argument: the folder with the programs.
echo "without a limit: $("$1/requests")"
if [ -d /sys/fs/cgroup/cpu ]; then # the older control groups
    group=/sys/fs/cgroup/cpu/rides; mkdir -p $group
    echo 100000 > $group/cpu.cfs_period_us; echo 50000 > $group/cpu.cfs_quota_us
else
    group=/sys/fs/cgroup/rides; mkdir -p $group; echo "50000 100000" > $group/cpu.max
fi
echo "half a core:     $(sh -c "echo \$\$ > $group/cgroup.procs; exec $1/requests")"
rmdir $group
