#!/bin/sh
# What the usual tools say in our small world. Needs sudo. Argument: Python 3.15.
for command in "nslookup rides.example" "nslookup nobody.rides.example" \
    "ping -c 2 api.rides.example" "dig rides.example" "dig +short blog.rides.example" \
    "dig +trace +nodnssec rides.example"; do
    echo "\$ $command"
    "$1" world.py $command
done
