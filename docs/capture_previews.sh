#!/bin/bash
# Render README previews from the 3D page (headless Chrome + ffmpeg). Usage: ./docs/capture_previews.sh
cd "$(dirname "$0")"
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TMP=$(mktemp -d)
shot() { "$CH" --headless=new --use-angle=swiftshader --enable-unsafe-swiftshader --hide-scrollbars --window-size=1280,720 \
  --virtual-time-budget=8000 --screenshot="$1" "file://$PWD/index.html?capture=1&ch=$2&t=$3" >/dev/null 2>&1; }
n=0
for ch in 0 1 2 3 4 5; do for t in 2.0 2.3 2.6 2.9 3.2 3.5 3.8 4.1 4.4 4.7 5.0 5.3 5.6 5.9 6.2; do
  shot "$TMP/a_$(printf %04d $n).png" $ch $t; n=$((n+1)); done; done
n=0
for i in $(seq 0 39); do t=$(echo "0.2 + $i * 0.16" | bc); shot "$TMP/b_$(printf %04d $n).png" 6 $t; n=$((n+1)); done
mkdir -p animations
for set in a:pacetwin_explainer:7 b:pacetwin_chip:10; do IFS=: read p name fps <<< "$set"
  ffmpeg -y -loglevel error -framerate $fps -i "$TMP/${p}_%04d.png" -vf "scale=900:-1:flags=lanczos,palettegen=max_colors=160" "$TMP/pal.png"
  ffmpeg -y -loglevel error -framerate $fps -i "$TMP/${p}_%04d.png" -i "$TMP/pal.png" -lavfi "scale=900:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=4" "animations/$name.gif"
done
rm -rf "$TMP"; ls -la animations
