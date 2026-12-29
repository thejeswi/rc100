#!/usr/bin/env bash
# sync sources to a scratch dir on the render machine, run a blender script there, pull PNGs back
# usage: bz.sh script.py [args...]
set -e
cd "$(dirname "$0")"
H=${RENDER_HOST:?set RENDER_HOST=user@machine}; D=${RENDER_DIR:-rc100-work}
rsync -a --exclude app --exclude .git --exclude '*.blend*' --exclude rc100.glb --exclude refs --exclude '*.png' --exclude __pycache__ ./ $H:$D/
ssh -o BatchMode=yes $H "set -o pipefail; cd ~/$D && mkdir -p parts/out crops web && ~/blender-4.3.2-linux-x64/blender -b --factory-startup -P $* 2>&1 | grep -vE 'INFO: |^(Fra:|Saved|Time|Info|Blender|Read|$)' | tail -40"
rsync -a --prune-empty-dirs --include="*/" --include="*.png" --include="web/*" --exclude="*" $H:$D/ ./
