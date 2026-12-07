#!/bin/bash
# Aloha 243 S6 3D landing clips (approach A, touchdown+rollout B+C). Run on the MacBook Pro (Metal GPU).
# Produces ../out/s6_3d_A.mp4 (9.2 s = 276 frames, page t 0-9.2) and ../out/s6_3d_BC.mp4 (8.0 s = 240 frames, page t 9.2-17.2).
# These are spliced into S6 by ../s5-s8-grafik/render.sh (it calls this script). Needs render/aloha-s1s2/ext/models (737) via the models symlink.
set -e
cd "$(dirname "$0")"
[ -d ../node_modules/three ] || (cd .. && npm i --no-save three@0.160.0 playwright@1.63.0)
npx playwright install chromium >/dev/null 2>&1 || true
[ -e node_modules ] || ln -s ../node_modules node_modules
[ -e models ] || ln -s ../../aloha-s1s2/ext/models models
mkdir -p ../out
export PORT=${PORT:-8851}
node shot.js video ../out/s6_3d_A.mp4 30 9.2
node shot.js video ../out/s6_3d_BC.mp4 30 17.2 9.2
