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
if [ "$(uname)" = Linux ]; then
    cc -shared -fPIC -o "$dir/slow_dns.so" scripts/slow_dns.c -ldl || exit 1
    VECTRA_SLOW_DNS=1 LD_PRELOAD="$dir/slow_dns.so" blood test --tag network || failed=1
else
    echo "The tests with a slow DNS lookup only run on Linux. Here they pass without checking anything."
    blood test --tag network || failed=1
fi
blood build vectra_cli.main -o "$dir/vectra-cli" && python3 scripts/test_cli.py "$dir/vectra-cli" && python3 scripts/test_run.py "$dir/vectra-cli" && python3 scripts/test_ask.py "$dir/vectra-cli" && python3 scripts/test_upload.py "$dir/vectra-cli" && python3 scripts/test_import.py "$dir/vectra-cli" && python3 scripts/test_script_process.py "$dir/vectra-cli" || failed=1
exit "$failed"
