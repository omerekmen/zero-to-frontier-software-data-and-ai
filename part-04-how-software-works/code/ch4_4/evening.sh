#!/usr/bin/env bash
# Tells how the evening went. Usage: evening.sh LOG
log=$1
if [[ ! -r $log ]]; then
    echo "evening.sh: cannot read '$log'" >&2
    exit 1
fi

echo "requests: $(wc -l < "$log")"
echo "errors:   $(grep -c ' 500 ' "$log")"
for hour in 17 18 19 20; do
    echo "$hour:00     $(grep -c "T$hour:" "$log")"
done
