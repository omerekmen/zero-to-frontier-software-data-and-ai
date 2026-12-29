#!/bin/sh
# Asks a real database about every question in the crate `shelf`, and keeps the answers in `.sqlx`.
# Then the house can be built without a database. It needs PostgreSQL 19 and uv.
cd "$(dirname "$0")" || exit 1
rm -rf .sqlx && mkdir .sqlx
touch crates/shelf/src/lib.rs
SQLX_OFFLINE_DIR="$PWD/.sqlx" uv run --frozen --project .. ../shelf.py sh -c '
    psql() { "${PG_BIN:-/usr/lib/postgresql/19/bin}/psql" -q -h "$SHELF" -U rides postgres "$@"; }
    psql -f crates/shelf/migrations/2_numbers.sql
    DATABASE_URL="postgres://rides@localhost/postgres?host=$SHELF" cargo check -q -p shelf'
