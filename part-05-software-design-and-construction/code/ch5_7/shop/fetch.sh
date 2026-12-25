#!/bin/sh
# Fetches the source code of a real shop program, and counts who reads which field of an order.
# Nothing of it is started or installed. Usage, with an empty folder and Git:
#   sh fetch.sh FOLDER && python3.15 -I read.py FOLDER/saleor/saleor ../shop.csv
set -e
cd "$1"
git clone -q --depth 1 --filter=blob:none --no-checkout --branch 3.23.50 \
    https://github.com/saleor/saleor
cd saleor
git sparse-checkout set --no-cone '/saleor/**/*.py'
git checkout -q 3.23.50
