#!/usr/bin/env bash
# Exercise 8: packs all logs of a folder. Usage: compress.sh FOLDER
set -euo pipefail
if [[ ! -d $1 ]]; then
    echo "compress.sh: '$1' is not a folder" >&2
    exit 1
fi
shopt -s nullglob # a folder without logs is fine
for file in "$1"/*.log; do
    gzip -- "$file"
done
echo "All logs are packed"
