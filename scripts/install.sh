#!/bin/sh
# Builds Vectra and installs it for this user on Linux, with an entry in the application menu: scripts/install.sh
# Removes it again, but not your settings, history or collections: scripts/install.sh --remove
# PREFIX is where it goes, instead of ~/.local.
set -eu
cd "$(dirname "$0")/.."
prefix=${PREFIX:-$HOME/.local}
# The links have this path in them, so it is always written in the same way.
while [ "${prefix%/}" != "$prefix" ]; do prefix=${prefix%/}; done
case $prefix in /*) ;; *) echo "PREFIX has to be a whole path." >&2; exit 1 ;; esac
own=$prefix/lib/vectra
fonts="JetBrainsMonoNL-Regular.ttf OFL.txt Inter-Regular.ttf Inter-Medium.ttf Inter-SemiBold.ttf OFL-Inter.txt"
menu=$prefix/share/applications/vectra.desktop
icon=$prefix/share/icons/hicolor/scalable/apps/vectra.svg

[ "$(uname)" = Linux ] || { echo "This is for Linux. README.md says how to build Vectra on other systems." >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || { echo "Run this as your own user, not as root." >&2; exit 1; }

# Only a link that this script made, never another program with the same name.
is_ours() { [ "$(readlink "$1" 2>/dev/null)" = "$own/${1##*/}" ]; }
# Such a link is made first and removed last, so without one the other files are somebody else's.
is_installed() { is_ours "$prefix/bin/vectra" || is_ours "$prefix/bin/vectra-cli"; }

if [ "${1:-}" = --remove ]; then
    is_installed || { echo "Vectra isn't installed in $prefix, so nothing was removed." >&2; exit 1; }
    rm -f "$own/vectra" "$own/vectra-cli" "$own/vectra-window" "$own/fonts.conf" "$menu" "$icon"
    for name in $fonts; do rm -f "$own/fonts/$name"; done
    # Another file in them stays.
    for folder in "$own/fonts" "$own"; do rmdir "$folder" 2> /dev/null || true; done
    for name in vectra vectra-cli; do if is_ours "$prefix/bin/$name"; then rm "$prefix/bin/$name"; fi; done
    echo "Removed Vectra. Your settings are still in ${XDG_CONFIG_HOME:-$HOME/.config}/vectra."
    exit
fi
[ $# -eq 0 ] || { echo "usage: scripts/install.sh [--remove]" >&2; exit 1; }

for tool in blood clang; do
    command -v "$tool" > /dev/null || { echo "$tool is missing. README.md lists what Vectra needs." >&2; exit 1; }
done
for file in "$prefix/bin/vectra" "$prefix/bin/vectra-cli" "$own" "$menu" "$icon"; do
    { [ -e "$file" ] || [ -L "$file" ]; } || continue
    case $file in "$prefix"/bin/*) is_ours "$file" && continue ;; *) is_installed && continue ;; esac
    echo "$file is there already, and isn't from this script." >&2
    exit 1
done

# These versions can build wrong code when they optimise for speed. Blood says so, and that optimising for size isn't affected.
size=
case $("${BLOOD_CC:-clang}" --version | head -n 1) in
    *"version 23.1."[0-6]*) size=--opt=s; echo "This Clang has a known bug with fast code, so Vectra is built small instead." ;;
esac

new=$(mktemp -d)
trap 'rm -r "$new"' EXIT
echo "Building Vectra. This takes a few minutes the first time."
blood build vectra_app.main --release $size -o "$new/vectra-window"
blood build vectra_cli.main --release $size -o "$new/vectra-cli"

cat > "$new/vectra" <<'EOF'
#!/bin/sh
# Starts Vectra with its own font.
own=$(dirname "$(readlink -f "$0")")
if [ -z "${FONTCONFIG_FILE:-}" ] && [ -f "$own/fonts.conf" ]; then export FONTCONFIG_FILE="$own/fonts.conf"; fi
exec "$own/vectra-window" "$@"
EOF
mkdir -p "$own/fonts" "$prefix/bin" "${menu%/*}" "${icon%/*}"
for name in vectra vectra-cli; do ln -sfn "$own/$name" "$prefix/bin/$name"; done
for name in vectra-window vectra vectra-cli; do
    # Moving it into place also works while the old one runs.
    install -m 755 "$new/$name" "$own/$name.new"
    mv -T "$own/$name.new" "$own/$name"
done
for name in $fonts; do install -m 644 "vectra-app/fonts/$name" "$own/fonts/"; done
install -m 644 vectra-app/fonts.conf "$own/fonts.conf"
install -m 644 packaging/vectra.svg "$icon"
# The menu may not know ~/.local/bin.
while IFS= read -r line; do
    case $line in Exec=*) printf 'Exec="%s"\n' "$own/vectra" ;; *) printf '%s\n' "$line" ;; esac
done < packaging/vectra.desktop > "$new/menu"
install -m 644 "$new/menu" "$menu"

echo "Installed. Start Vectra from the application menu, or with $prefix/bin/vectra."
case :$PATH: in *:"$prefix/bin":*) ;; *) echo "$prefix/bin isn't in your PATH, so shells need the whole path." ;; esac
