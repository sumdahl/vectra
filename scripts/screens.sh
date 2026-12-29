#!/bin/sh
# Draws every screen into a folder of PNG pictures: scripts/screens.sh [folder]. Needs ImageMagick and a graphics driver.
cd "$(dirname "$0")/.." || exit 1
out=${1:-build/screens}
mkdir -p "$out" || exit 1
VECTRA_SCREENS=$out blood test --tag screens || exit 1
for picture in "$out"/*.ppm; do magick "$picture" "${picture%.ppm}.png" && rm "$picture"; done
ls "$out"
