#!/bin/sh
# The same question to three name servers, and to the resolver. Argument: Python 3.15.
"$1" world.py > /dev/null &
world=$!
sleep 1
for command in "rides.example A 127.0.0.2" "rides.example A 127.0.0.3" \
    "rides.example A 127.0.0.5" "rides.example"; do
    echo "\$ python ask.py $command"
    "$1" ask.py $command
done
kill $world
