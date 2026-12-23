#!/usr/bin/env bash
# Builds a package from evening.sh. Usage: make_package.sh FOLDER VERSION [ORDER]
set -euo pipefail
folder=$1
version=$2

tree=$(mktemp --directory)
trap 'rm -r -- "$tree"' EXIT
install -D "$(dirname "$0")/evening.sh" "$tree/usr/bin/evening"
mkdir "$tree/DEBIAN" "$folder" 2> /dev/null || true
cat > "$tree/DEBIAN/control" << END
Package: evening
Version: $version
Architecture: all
Maintainer: Ada <ada@rides.example>
Depends: bash, grep
Description: Tells how the evening of Rides went
END
if (($# == 3)); then # root will follow this order when somebody installs the package
    printf '#!/bin/sh\n%s\n' "$3" > "$tree/DEBIAN/postinst"
    chmod 755 "$tree/DEBIAN/postinst"
fi
chmod 755 "$tree"
dpkg-deb --root-owner-group --build "$tree" "$folder" > /dev/null
