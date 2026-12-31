#!/usr/bin/env bash
# GitHub Pages serves the site from a sub-folder. Next prefixes its own files,
# but not the images and font that the app and its stylesheets name from the root.
set -euo pipefail
cd "$(dirname "$0")/out"
grep -rlE "[(\"']/(atlas/|inter\.woff2|(welding-cover|press|warehouse|weld)\.webp)" . --include='*.js' --include='*.css' --include='*.html' \
  | xargs sed -i -E "s#([(\"'])/(atlas/|inter\.woff2|(welding-cover|press|warehouse|weld)\.webp)#\1${PAGES_BASE_PATH}/\2#g"
