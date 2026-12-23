#!/usr/bin/env bash
# Works for a while with a file of its own, and takes the file away when it ends.
mkdir -p work
notes=$(mktemp work/notes-XXXX)
trap 'rm "$notes"; echo "worker: cleaned up"' EXIT
sleep 300 &
wait
