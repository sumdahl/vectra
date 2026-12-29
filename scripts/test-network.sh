#!/bin/sh
# Runs the tests that need the network, against the Go test server on this computer. The server stops when this script does.
cd "$(dirname "$0")/.." || exit 1
dir=$(mktemp -d) || exit 1
trap 'touch "$dir/stop"; wait; rm -r "$dir"' EXIT
(cd testserver && go build -o "$dir/" .) || exit 1
# The server runs until its input ends. A named pipe would be simpler, but Windows programs can't read one of Git Bash.
{ until [ -e "$dir/stop" ]; do sleep 0.2; done; } | "$dir/testserver" > "$dir/addresses" &
tries=0
until [ -s "$dir/addresses" ]; do
    tries=$((tries + 1))
    [ "$tries" -lt 100 ] || { echo "The test server didn't start." >&2; exit 1; }
    sleep 0.1
done
VECTRA_TESTSERVER=$(cat "$dir/addresses")
export VECTRA_TESTSERVER
failed=0
# The window's program is also what ends the programs that Vectra starts.
blood build vectra_app.main -o "$dir/vectra" || exit 1
VECTRA_GUARD="$dir/vectra"
VECTRA_MCP_PROGRAM="$dir/testserver"
export VECTRA_GUARD VECTRA_MCP_PROGRAM
if [ "$(uname)" = Linux ]; then
    cc -shared -fPIC -o "$dir/slow_dns.so" scripts/slow_dns.c -ldl || exit 1
    VECTRA_SLOW_DNS=1 LD_PRELOAD="$dir/slow_dns.so" blood test --tag network || failed=1
else
    echo "The tests with a slow DNS lookup only run on Linux. Here they pass without checking anything."
    blood test --tag network || failed=1
fi
blood build vectra_cli.main -o "$dir/vectra-cli" && for test in cli run ask upload import docs script_process grpc code oauth streams signing certificates; do
    python3 "scripts/test_$test.py" "$dir/vectra-cli" || failed=1
done || failed=1
python3 scripts/test_program.py "$dir/vectra" "$dir/vectra-cli" || failed=1
exit "$failed"
