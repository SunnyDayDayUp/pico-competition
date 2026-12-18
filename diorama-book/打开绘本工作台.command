#!/bin/bash
set -eu
cd "$(dirname "$0")/studio"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x node_modules/.bin/electron || ! -x node_modules/.bin/esbuild ]]; then
    npm ci --no-audit --no-fund
fi
if [[ ! -f web/viewer.bundle.js || desktop/viewer.js -nt web/viewer.bundle.js || desktop/frame.mjs -nt web/viewer.bundle.js ]]; then
    npm run build
fi
if [[ "$(uname -s)" = Darwin ]]; then
    if [[ ! -d dist/入卷.app ]]; then
        node -e 'require("electron")'
        python3 desktop/package-mac.py
    fi
    if /usr/bin/open "$PWD/dist/入卷.app"; then exit 0; fi
    exec "$PWD/dist/入卷.app/Contents/MacOS/Electron"
fi
exec node_modules/.bin/electron .
