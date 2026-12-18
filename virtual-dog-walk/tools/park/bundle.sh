#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
export NODE_PATH="${NODE_PATH:-$PWD/tools/park/node_modules}"
out=build/park/site
mkdir -p "$out/assets"
node tools/park/record-review.mjs
"${ESBUILD:-$NODE_PATH/.bin/esbuild}" tools/park/web/park.js --bundle --define:__SHARE__=false --loader:.bin=binary --loader:.webp=binary --minify --legal-comments=inline --outfile="$out/park.js"
cp tools/park/web/index.html "$out"
cp "$NODE_PATH/three/LICENSE" "$out/three-license.txt"
cp "$NODE_PATH/mp4-muxer/LICENSE" "$out/mp4-license.txt"
cp app/src/park/assets/park/*.glb "$out/assets/"
python3 tools/park/offline.py
mkdir -p simulator
cp "$out/../shiba-park.html" simulator/shiba-park.html
