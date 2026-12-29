#!/bin/sh
# Runs every check on every package. It keeps going after a failure, and fails at the end if any check did.
cd "$(dirname "$0")/.." || exit 1
failed=0
check() {
    printf '\n=== %s\n' "$*"
    "$@" || failed=1
}
check blood pkg fetch
check blood check
check blood test --skip-tag network,screens,budget
check ./scripts/test-network.sh
check blood lint vectra vectra.curl vectra-app
[ "$failed" -eq 0 ] && echo "All checks passed." || echo "Some checks failed." >&2
exit "$failed"
