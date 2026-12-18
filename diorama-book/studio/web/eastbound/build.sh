#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B build.py
../../node_modules/.bin/esbuild preview.mjs --bundle --target=chrome120 --outfile=player.js --minify --legal-comments=eof
