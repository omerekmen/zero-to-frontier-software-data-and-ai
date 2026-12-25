#!/bin/sh
# Fetches the descriptions of two real doors, as they were on ten different days, and counts what
# has changed. Nothing is sent to these doors, and nothing of the descriptions is copied: real.csv
# only holds the numbers. Usage, with an empty folder (about 150 MB, and it needs Git):
#   sh fetch.sh python3.15 FOLDER
set -e
python=$1; folder=$2; here=$(cd "$(dirname "$0")" && pwd)
for name in github/rest-api-description stripe/openapi; do
    git clone -q --filter=blob:none --no-checkout "https://github.com/$name" "$folder/${name%/*}"
done
while read -r who day commit path; do
    git -C "$folder/$who" show "$commit:$path" > "$folder/$who-$day.json"
done << 'LIST'
github 2022-11-28 c214bae9bdd474a931640b9ae54f618b214c7cb9 descriptions/api.github.com/api.github.com.2022-11-28.json
github 2023-12-22 469b7ec7f325a410bd84d80e68502caf56f7ca9a descriptions/api.github.com/api.github.com.2022-11-28.json
github 2024-12-19 514289f8461878896821924a9dcd6198d55f146b descriptions/api.github.com/api.github.com.2022-11-28.json
github 2025-12-22 5bd5ffd03f011e3b5e025fe7b7d57caeb956068a descriptions/api.github.com/api.github.com.2022-11-28.json
github 2026-12-22 2c83f27ea116417f203992470beb991a745a9aea descriptions/api.github.com/api.github.com.2022-11-28.json
github new 2c83f27ea116417f203992470beb991a745a9aea descriptions/api.github.com/api.github.com.2026-03-10.json
stripe 2022-12-22 5d6c6901311d105263abceaee356a7c253188ee1 openapi/spec3.json
stripe 2023-12-21 44317d7503c81a39778d1251c8d6c590e58b2ab4 openapi/spec3.json
stripe 2024-12-14 f0a1a3ef6a1f0deb7ddeb7ff8a65d36283477c5a openapi/spec3.json
stripe 2025-12-12 03af40466c67b98705b1453e929eb801fd8b5b03 openapi/spec3.json
stripe 2026-12-16 900f92cf551018fb93f1151eb710e43f2442c529 latest/openapi.spec3.json
LIST
"$python" -B "$here/count.py" "$folder"
