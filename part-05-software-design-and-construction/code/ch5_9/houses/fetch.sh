#!/bin/sh
# Fetches the files with which twelve open programs are started, and counts what they start.
# Nothing of it is started here: read.py only reads the names. The files change from day to day,
# so houses.csv says what they looked like on December 25, 2026. Usage, with an empty folder:
#   sh fetch.sh python3 FOLDER      (this Python needs the package PyYAML, 6.0.3 or newer)
set -e
while read -r name place; do
    curl -sSf --max-time 30 -o "$2/$name.yml" "https://raw.githubusercontent.com/$place"
done << 'LIST'
paperless paperless-ngx/paperless-ngx/HEAD/docker/compose/docker-compose.postgres.yml
plausible plausible/community-edition/HEAD/compose.yml
immich immich-app/immich/HEAD/docker/docker-compose.yml
netbox netbox-community/netbox-docker/HEAD/docker-compose.yml
mastodon mastodon/mastodon/HEAD/docker-compose.yml
langfuse langfuse/langfuse/HEAD/docker-compose.yml
superset apache/superset/HEAD/docker-compose.yml
erpnext frappe/frappe_docker/HEAD/pwd.yml
supabase supabase/supabase/HEAD/docker/docker-compose.yml
boutique GoogleCloudPlatform/microservices-demo/HEAD/release/kubernetes-manifests.yaml
plane makeplane/plane/HEAD/docker-compose.yml
sentry getsentry/self-hosted/HEAD/docker-compose.yml
LIST
"$1" -I read.py "$2" ../houses.csv
