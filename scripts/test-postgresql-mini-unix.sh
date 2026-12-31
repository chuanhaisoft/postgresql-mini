#!/usr/bin/env bash

set -euo pipefail

root=$(cd "${1:?Usage: test-postgresql-mini-unix.sh <package-root>}" && pwd -P)
temporary=$(mktemp -d)
port=$((54000 + $$ % 10000))
started=false

cleanup() {
    status=$?
    if [ "$started" = true ]; then
        "$root/bin/pg_ctl" -D "$temporary/data" -m fast -w stop || status=1
    fi
    if [ "$status" -ne 0 ] && [ -f "$temporary/server.log" ]; then
        cat "$temporary/server.log" >&2
    fi
    rm -rf "$temporary"
    exit "$status"
}
trap cleanup EXIT

export PGSSLMODE=disable
if [ "$(uname -s)" != Darwin ]; then
    export LD_LIBRARY_PATH="$root/lib:$root/bin${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

"$root/bin/initdb" -D "$temporary/data" --username=postgres --auth=trust \
    --encoding=UTF8 --locale=C --no-sync
"$root/bin/pg_ctl" -D "$temporary/data" -l "$temporary/server.log" \
    -o "-h 127.0.0.1 -p $port -F" -w start
started=true

query() {
    "$root/bin/psql" -X -v ON_ERROR_STOP=1 -qtAX \
        -h 127.0.0.1 -p "$port" -U postgres -d postgres -c "$1"
}

test "$(query "SHOW server_encoding")" = UTF8
test "$(query "SELECT extname FROM pg_extension WHERE extname = 'plpgsql'")" = plpgsql
test "$(query "CREATE TABLE mini_smoke (value text); INSERT INTO mini_smoke VALUES ('B variant'); SELECT count(*) FROM mini_smoke")" = 1
echo "PostgreSQL Mini B Unix smoke test passed"
