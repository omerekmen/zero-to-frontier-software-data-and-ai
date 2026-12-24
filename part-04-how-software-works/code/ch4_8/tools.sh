#!/bin/sh
# Questions from the command line. Argument: Python 3.15.
"$1" rides_page.py > /dev/null &
server=$!
sleep 1.5
show() {
    printf '$ %s\n' "$1"
    eval "$1" 2>&1 | tr -d '\r'
}
page=http://localhost:8000
show "curl --silent --head $page"
show "curl --silent --verbose $page/museum" | grep '^[$><T]'
tag=$(curl --silent --head $page | sed -n 's/^ETag: \(.*\)\r$/\1/p')
show "curl --silent --include --header 'If-None-Match: $tag' $page"
show "curl --silent --request DELETE --write-out '%{http_code}, allowed: %header{allow}\n' $page"
kill $server
