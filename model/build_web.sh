#!/usr/bin/env bash
# web/slim.glb (from export_web.py, then slim_web.py) -> tryon/dist (static files for /rc100/tryon/)
set -e; cd "$(dirname "$0")"
npx -y @gltf-transform/cli@4 optimize web/slim.glb web/rc100-web.glb --compress meshopt --join false --flatten false --instance false --palette false --simplify false >/dev/null
(cd tryon && npm run -s build 2>&1 | grep -i error || true)
cp web/rc100-web.glb web/fit.json web/rig.json tryon/sheet.json tryon/index.html tryon/dist/
A=$([ -d app ] && echo app || echo ..)   # site root: app/ in the work copy, one level up in this repo
python3 $A/shared/nav.py >/dev/null; cp tryon/index.html tryon/dist/
python3 pics.py $A
# pictures of parts and views: serve the site, then: cd tryon && node thumbs.mjs <address of /rc100/tryon/> dist/thumbs ; screenshots for home and sharing: node demo.mjs <address of /rc100/> <site root>/shared/demo [folder for big PNGs]
ls -la tryon/dist
