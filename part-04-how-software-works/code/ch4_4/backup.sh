#!/usr/bin/env bash
# Packs a folder and keeps the newest seven archives. Usage: backup.sh FOLDER TARGET
set -euo pipefail

if (($# != 2)); then
    echo "usage: backup.sh FOLDER TARGET" >&2
    exit 2
fi
folder=$1
target=$2

exec 9> "$target/.lock" # stops here if the target does not exist
flock --nonblock 9 || {
    echo "backup.sh: another backup is running" >&2
    exit 1
}

new=$(mktemp "$target/.new-XXXXXX")
trap 'rm --force -- "$new"' EXIT # nothing half-finished stays behind

tar --create --gzip --file "$new" --directory "$folder" .
gzip --test "$new"
sync "$new"
mv -- "$new" "$target/rides-$(date +%Y-%m-%dT%H%M%S.%N).tar.gz"
sync "$target"

find "$target" -maxdepth 1 -name 'rides-*.tar.gz' | sort --reverse | tail -n +8 |
    xargs --no-run-if-empty --delimiter '\n' rm --
