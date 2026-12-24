#!/bin/sh
# Asks our web server a few questions. Argument: the folder with the compiled programs.
export no_proxy='*'
"$1/rides" threads 127.0.0.1:8000 &
server=$!
sleep 0.3
show() {
    echo "\$ $1"
    sh -c "$1" | tr -d '\r'
}
show 'curl -s "localhost:8000/price?city=Lisbon&km=6.4"'
show 'curl -s -d "city=Lisbon&km=6.4" localhost:8000/rides'
show 'curl -s -i localhost:8000/taxi'
show 'curl -s -i -X DELETE localhost:8000/rides'
kill $server
