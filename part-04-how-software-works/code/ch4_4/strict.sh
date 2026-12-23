#!/usr/bin/env bash
# What each part of `set -euo pipefail` changes, and what it does not see.
# shellcheck disable=SC2016 # the other shell must see the dollars
try() {
    echo "\$ $*"
    bash /dev/stdin <<< "$*"
    echo "  exit status $?"
}

try 'cd /not-there; echo "goes on"'
try 'set -e; cd /not-there; echo "goes on"'
try 'echo "rm -rf $folder/*"'
try 'set -u; echo "rm -rf $folder/*"'
try 'cat not-there | gzip > /tmp/new.gz'
try 'set -o pipefail; cat not-there | gzip > /tmp/new.gz'

echo
try 'set -e; copy() { false; echo "goes on"; }; if copy; then echo "all is well"; fi'
try 'set -e; export day=$(cat not-there); echo "goes on"'
