#!/bin/sh
# Runs the tests that need the network, against the Go test server on this computer. The server stops when this script does.
cd "$(dirname "$0")/.." || exit 1
dir=$(mktemp -d) || exit 1
trap 'exec 3>&-; wait; rm -r "$dir"' EXIT
(cd testserver && go build -o "$dir/testserver" .) || exit 1
mkfifo "$dir/input" || exit 1
"$dir/testserver" < "$dir/input" > "$dir/addresses" &
exec 3> "$dir/input"
tries=0
until [ -s "$dir/addresses" ]; do
    tries=$((tries + 1))
    [ "$tries" -lt 100 ] || { echo "The test server didn't start." >&2; exit 1; }
    sleep 0.1
done
VECTRA_TESTSERVER=$(cat "$dir/addresses") blood test --tag network
