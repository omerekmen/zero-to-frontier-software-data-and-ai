#!/usr/bin/env bash
# Writes the lists of a repository, and signs them. Usage: make_index.sh FOLDER
set -euo pipefail
cd "$1"
sleep 1 # web servers compare the times of files in whole seconds
apt-ftparchive packages . > Packages # every package with its checksums
new=$(mktemp)
apt-ftparchive release . > "$new" # the checksums of the file Packages
mv "$new" Release

if gpg --list-secret-keys rides > /dev/null 2>&1; then
    gpg --batch --yes --quiet --local-user rides --clearsign --output InRelease Release
else # without the key, only the old signature is left
    signature=$(sed --quiet '/^-----BEGIN PGP SIGNATURE/,$p' InRelease)
    printf -- '-----BEGIN PGP SIGNED MESSAGE-----\nHash: SHA512\n\n%s\n%s\n' \
        "$(cat Release)" "$signature" > InRelease
fi
