#!/bin/sh
# What scripts/install.sh leaves alone, with a stand-in for the compiler, so it takes a second: scripts/test_install.sh
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
mkdir "$work/tools"
# Writes a program that says its version to the file after -o. FAIL makes the build fail.
cat > "$work/tools/blood" <<'EOF'
#!/bin/sh
[ -z "${FAIL:-}" ] || exit 1
while [ "$1" != -o ]; do shift; done
printf '#!/bin/sh\necho "vectra %s"\n' "${VERSION:-1}" > "$2"
EOF
printf '#!/bin/sh\necho "clang version 19.1.0"\n' > "$work/tools/clang"
# A desktop whose font is $FONT, on a computer that only has Test Sans.
printf '#!/bin/sh\necho "\047${FONT:-Test Sans} 11\047"\n' > "$work/tools/gsettings"
printf '#!/bin/sh\nprintf "Test Sans"\n' > "$work/tools/fc-match"
chmod +x "$work/tools/"*
export PATH="$work/tools:$PATH"

failed=0
bad() { echo "FAILED: $case_name: $1" >&2; failed=1; }
start() { case_name=$1; PREFIX="$work/$2"; export PREFIX; mkdir -p "$PREFIX"; }
install_it() { ./scripts/install.sh "$@" > "$work/said" 2>&1; }
files() { find "$PREFIX" ! -type d | sort; }

start "it installs, installs again, and removes" "a folder"
install_it || bad "it didn't install"
VERSION=2 install_it || bad "it didn't install again"
[ "$("$PREFIX/bin/vectra-cli")" = "vectra 2" ] || bad "the old version is still there"
FAIL=1 install_it && bad "a failed build was no error"
[ "$("$PREFIX/bin/vectra")" = "vectra 2" ] || bad "a failed build changed something"
install_it --remove || bad "it didn't remove"
[ -z "$(files)" ] || bad "it left $(files)"

for theirs in lib/vectra/vectra lib/vectra/vectra-cli lib/vectra/notes share/applications/vectra.desktop share/icons/hicolor/scalable/apps/vectra.svg bin/vectra bin/vectra-cli; do
    start "somebody else's $theirs" "$theirs-1"
    mkdir -p "$PREFIX/${theirs%/*}"
    echo theirs > "$PREFIX/$theirs"
    install_it --remove || true
    [ "$(cat "$PREFIX/$theirs" 2>/dev/null)" = theirs ] || { bad "--remove deleted it"; mkdir -p "$PREFIX/${theirs%/*}"; echo theirs > "$PREFIX/$theirs"; }
    install_it && bad "it installed over it"
    [ "$(cat "$PREFIX/$theirs")" = theirs ] || bad "installing changed it"
    [ "$(files)" = "$PREFIX/$theirs" ] || bad "a refused install left files"
done

start "a file of the user beside the programs" mine
install_it || bad "it didn't install"
echo mine > "$PREFIX/lib/vectra/notes"
install_it --remove || bad "--remove ended with an error"
[ "$(files)" = "$PREFIX/lib/vectra/notes" ] || bad "it left $(files)"

start "the font of the desktop" "a font"
conf="$PREFIX/lib/vectra/fonts.conf"
install_it || bad "it didn't install"
grep -q '<string>Test Sans</string>' "$conf" || bad "it doesn't use the desktop's font"
printf '#!/bin/sh\necho "$FONTCONFIG_FILE $*"\n' > "$PREFIX/lib/vectra/vectra-window"
[ "$(env -u FONTCONFIG_FILE "$PREFIX/bin/vectra" a "b c")" = "$conf a b c" ] || bad "the window doesn't get the font"
[ "$(FONTCONFIG_FILE=/mine "$PREFIX/bin/vectra")" = "/mine " ] || bad "it replaced the user's own Fontconfig file"
FONT="Gone Sans" install_it || bad "it didn't install again"
[ ! -e "$conf" ] || bad "it asks for a font that isn't installed"

start "a slash at the end of PREFIX" slash
PREFIX="$PREFIX/" install_it || bad "it didn't install"
install_it --remove || bad "it didn't remove"
[ -z "$(files)" ] || bad "it left $(files)"

[ "$failed" -eq 0 ] && echo "The install script leaves other files alone."
exit "$failed"
