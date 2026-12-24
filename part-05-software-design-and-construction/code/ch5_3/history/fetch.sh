#!/bin/sh
# Every change to the modules of pytest, from the day they moved to src/ until version 9.2.0.
# It fetches the history, but not the contents of the files. Usage, with an empty folder:
#   sh fetch.sh FOLDER && python3.15 pack.py FOLDER/log.txt pytest.csv
set -e
cd "$1"
git clone -q --filter=blob:none --no-checkout https://github.com/pytest-dev/pytest
git -C pytest log --reverse --no-merges --format=@%ad --date=short --name-only \
    eaa882f3d^..9.2.0 -- 'src/_pytest/*.py' > log.txt
