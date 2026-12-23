#!/usr/bin/env bash
# Packs a folder and keeps the newest seven archives. Usage: backup_bad.sh FOLDER TARGET
cd $1
tar -cz * > $2/rides-$(date +%s).tar.gz
cd $2
rm $(ls -t | tail -n +8)
echo "Backup done"
