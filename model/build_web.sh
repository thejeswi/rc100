#!/usr/bin/env bash
# web/raw.glb -> tryon/dist (static files for /rc100/tryon/)
set -e; cd "$(dirname "$0")"
npx -y @gltf-transform/cli@4 optimize web/raw.glb web/rc100-web.glb --compress meshopt --join false --flatten false --instance false --palette false --simplify false >/dev/null
(cd tryon && npm run -s build 2>&1 | grep -i error || true)
cp web/rc100-web.glb web/fit.json web/rig.json tryon/index.html tryon/dist/
A=$([ -d app ] && echo app || echo ..)   # site root: app/ in the work copy, one level up in this repo
python3 $A/shared/nav.py >/dev/null; cp tryon/index.html tryon/dist/
convert rc100_side.png -quality 82 $A/shared/bike.webp   # picture on the home page
ls -la tryon/dist
