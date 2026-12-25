#!/bin/sh
# Fetches Django, and counts which of its parts know each other. Nothing of it is installed or
# started: read.py opens the package like a book. Usage, with an empty folder:
#   sh fetch.sh python3.15 FOLDER
set -e
"$1" -m pip download --quiet --no-deps --only-binary :all: --dest "$2" django==6.1.4
echo "941282c664a01ab88c5d895c53ddcd30bb171df880a8f21cae526823ee6ce57b  \
$2/django-6.1.4-py3-none-any.whl" | sha256sum --check --quiet
"$1" -I read.py "$2/django-6.1.4-py3-none-any.whl" ../promise.csv
