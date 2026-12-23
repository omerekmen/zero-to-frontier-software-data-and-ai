#!/usr/bin/env bash
# Exercise 8: packs all logs of a folder. Usage: compress_bad.sh FOLDER
cd $1
for file in $(ls *.log); do
    gzip $file
done
echo "All logs are packed"
