#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
cp ../index.html public/field-guide.html
cp PROCUREMENT.md public/procurement.md
cp CATALOG-EVIDENCE.md public/catalog-evidence.md
mkdir -p public/atlas && cp ../assets/atlas/*.webp public/atlas/
mkdir -p public/polyhaven && cp -r ../assets/polyhaven/. public/polyhaven/
mkdir -p public/robots && cp ../assets/robots/*.glb public/robots/
