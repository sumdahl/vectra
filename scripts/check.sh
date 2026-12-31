#!/bin/sh
# Runs every check on every package. It keeps going after a failure, and fails at the end if any check did.
cd "$(dirname "$0")/.." || exit 1
failed=0
check() {
    printf '\n=== %s\n' "$*"
    "$@" || failed=1
}
# DESIGN.md section 3: only the token file names a colour.
one_colour_file() {
    found=$(grep -rnE 'Color\.(from_rgb|srgb)|Color \{|0x[0-9a-fA-F]{6}([^0-9a-fA-F]|$)' "${1:-vectra-app}" --include='*.blood' |
        grep -vE '/theme(_tests)?\.blood:')
    [ -z "$found" ] && return 0
    printf 'Use a token from vectra-app/theme.blood instead of a colour here:\n%s\n' "$found" >&2
    return 1
}
# Blood's own controls have fixed colours, so a change of theme.blood wouldn't reach them.
one_control_library() {
    found=$(grep -rnE 'ui\.kit\.[A-Za-z_]+[({ ]' vectra-app --include='*.blood' | grep -vE '^[^:]+:[0-9]+: *///')
    [ -z "$found" ] && return 0
    printf 'Use a control from vectra-app/controls.blood instead:\n%s\n' "$found" >&2
    return 1
}
# The fonts are the ones from the official releases of JetBrains Mono 2.304 and Inter 4.1.
fonts_are_official() (
    cd vectra-app/fonts && [ -f OFL.txt ] && [ -f OFL-Inter.txt ] || return 1
    if command -v sha256sum > /dev/null; then sha256sum -c SHA256SUMS; else shasum -a 256 -c SHA256SUMS; fi
)
check one_colour_file
check one_control_library
check fonts_are_official
check blood pkg fetch
check blood check
check blood test --skip-tag network,screens,budget
# Once more, to print how long it took on this system.
check blood test vectra/store/collections_files_tests.blood -k "less than 200 ms" --show-output
check ./scripts/test-network.sh
check blood lint vectra vectra.agent vectra.assistant vectra.curl vectra.grpc vectra.load vectra.mcp vectra.mock vectra.oauth vectra.script vectra.store vectra-app vectra-cli
[ "$failed" -eq 0 ] && echo "All checks passed." || echo "Some checks failed." >&2
exit "$failed"
