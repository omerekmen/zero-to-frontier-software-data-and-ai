#!/bin/sh
# Shows which task waits for which. Usage: ./tree.sh PYTHON
"$1" hang.py &
sleep 1
"$1" -m asyncio pstree $! | sed 's| /.*/| |'
kill $!
