#!/bin/sh
# Builds quickjs-ng 0.18.0 and installs it in the folder given, or in /usr/local. Use your system's package instead if it has 0.18.
set -e
prefix=${1:-/usr/local}
dir=$(mktemp -d)
trap 'rm -r "$dir"' EXIT
curl -fsSL -o "$dir/quickjs.zip" https://github.com/quickjs-ng/quickjs/releases/download/v0.18.0/quickjs-amalgam.zip
sum=$({ sha256sum "$dir/quickjs.zip" 2>/dev/null || shasum -a 256 "$dir/quickjs.zip"; } | cut -d ' ' -f 1)
[ "$sum" = 6c05066a6b62b483e2ba0f83d7a16688c6958182b214bfd693529434cef84a9e ] || { echo "The download isn't the expected file." >&2; exit 1; }
unzip -q "$dir/quickjs.zip" -d "$dir"
cc -O2 -fPIC -D_GNU_SOURCE -c "$dir/quickjs-amalgam.c" -o "$dir/quickjs.o"
ar rcs "$dir/libqjs.a" "$dir/quickjs.o"
mkdir -p "$prefix/include" "$prefix/lib"
cp "$dir/quickjs.h" "$prefix/include/"
cp "$dir/libqjs.a" "$prefix/lib/"
