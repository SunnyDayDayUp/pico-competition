#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
export NODE_PATH="${NODE_PATH:-$PWD/tools/park/node_modules}"
out=build/park/share
mkdir -p "$out"
"${ESBUILD:-$NODE_PATH/.bin/esbuild}" tools/park/web/park.js --bundle --define:__SHARE__=true \
  --minify --legal-comments=inline --metafile="$out/modules.json" --outfile="$out/play.js"
python3 tools/park/share.py
