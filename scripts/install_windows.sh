#!/bin/sh
# Puts libcurl and quickjs-ng where the packages look for them on Windows: vectra/curl/vendor and vectra/script/vendor.
# Run it in Git Bash, with LLVM on PATH. Then add vectra/curl/vendor/bin to PATH, because Vectra needs libcurl-x64.dll there or beside it.
set -e
cd "$(dirname "$0")/.."
dir=$(mktemp -d)
trap 'rm -r "$dir"' EXIT
fetch() { # URL, SHA-256, file
    curl -fsSL --retry 3 -o "$3" "$1"
    [ "$(sha256sum "$3" | cut -d ' ' -f 1)" = "$2" ] || { echo "$1 isn't the expected file." >&2; exit 1; }
}
# Git Bash has no unzip, and its own tar can't read zip files. The one of Windows can.
unpack() { "$SYSTEMROOT/System32/tar.exe" -xf "$1" -C "$dir"; }
name=curl-8.24.0_5-win64-mingw
fetch "https://curl.se/windows/dl-8.24.0_5/$name.zip" 601c5d07538d7dfe3350f4c73c6ed6a49b21a6cf2c8d072fb609fb1cb8340042 "$dir/curl.zip"
unpack "$dir/curl.zip"
curl_to=vectra/curl/vendor
rm -rf "$curl_to"
mkdir -p "$curl_to/include" "$curl_to/lib" "$curl_to/bin"
cp -r "$dir/$name/include/curl" "$curl_to/include/"
cp "$dir/$name/bin/libcurl-x64.dll" "$curl_to/bin/"
cp "$dir/$name/COPYING.txt" "$curl_to/bin/libcurl-COPYING.txt"
# The list of functions doesn't say which file they are in.
{ echo "LIBRARY libcurl-x64.dll"; cat "$dir/$name/bin/libcurl-x64.def"; } > "$dir/curl.def"
# The dashes keep Git Bash from changing the options into paths.
llvm-lib -def:"$dir/curl.def" -machine:x64 -out:"$curl_to/lib/curl.lib"

fetch https://github.com/quickjs-ng/quickjs/releases/download/v0.18.0/quickjs-amalgam.zip 6c05066a6b62b483e2ba0f83d7a16688c6958182b214bfd693529434cef84a9e "$dir/quickjs.zip"
unpack "$dir/quickjs.zip"
js_to=vectra/script/vendor
rm -rf "$js_to"
mkdir -p "$js_to/include" "$js_to/lib"
cp "$dir/quickjs.h" "$js_to/include/"
clang -O2 -c "$dir/quickjs-amalgam.c" -o "$dir/quickjs.obj"
llvm-lib -out:"$js_to/lib/qjs.lib" "$dir/quickjs.obj"
