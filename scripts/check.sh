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
# The font is the one from the official JetBrains Mono 2.304 release.
font_is_official() {
    sum=$({ sha256sum "$1" 2>/dev/null || shasum -a 256 "$1"; } | cut -d ' ' -f 1)
    [ "$sum" = fb3b2575d7b0657359707993288f12a7360344d39387bb26050e276d61f6bd2a ] && [ -f "${1%/*}/OFL.txt" ]
}
check one_colour_file
check font_is_official vectra-app/fonts/JetBrainsMonoNL-Regular.ttf
check blood pkg fetch
check blood check
check blood test --skip-tag network,screens,budget
# Once more, to print how long it took on this system.
check blood test vectra/store/collections_files_tests.blood -k "less than 200 ms" --show-output
check ./scripts/test-network.sh
check blood lint vectra vectra.agent vectra.assistant vectra.curl vectra.grpc vectra.load vectra.mcp vectra.mock vectra.oauth vectra.script vectra.store vectra-app vectra-cli
[ "$failed" -eq 0 ] && echo "All checks passed." || echo "Some checks failed." >&2
exit "$failed"
