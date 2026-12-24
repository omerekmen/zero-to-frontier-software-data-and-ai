# What openssl and curl say about our server, in which everything is made by hand.
# Usage: sh tools.sh PYTHON FOLDER

"$1" visit.py "$2" > /dev/null 2>&1 &
server=$!
trap 'kill "$server"' EXIT
sleep 2
cd "$2" || exit

run() {
    printf '$ %s\n' "$1"
    sh -c "$1" 2>&1
    echo
}

run 'openssl x509 -in chain.pem -noout -subject -issuer -dates -ext subjectAltName'
run 'openssl verify -x509_strict -CAfile root.pem -untrusted chain.pem chain.pem'
run 'openssl s_client -connect localhost:8443 -CAfile root.pem -brief < /dev/null'
run 'curl -sS https://localhost:8443/'
run 'curl -sS --cacert root.pem -w "%{http_code} over HTTP/%{http_version}\n" -o page.html https://localhost:8443/'
run 'curl -sS --cacert root.pem --connect-to museum.test:443:localhost:8443 https://museum.test/'
run 'curl -sS --cacert root.pem --tls-max 1.2 https://localhost:8443/'
