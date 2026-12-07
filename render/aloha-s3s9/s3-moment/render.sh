#!/bin/bash
# Aloha 243 S3 "The moment" -> ../out/s3.mp4 (1920x1080, 30 fps, 38.09 s, no audio). Run on the MacBook Pro (Metal GPU).
# One render: the main page embeds cockpitpov/ (shot C, 20.1-26.5 s) as an iframe and drives it from renderAt(t).
# Needs the repo's render/aloha-s1s2/ext/models (737) and render/aloha-s1s2/s1/models (seat + scans) via the relative symlinks.
set -e
cd "$(dirname "$0")"
[ -d ../node_modules/three ] || (cd .. && npm i --no-save three@0.160.0 playwright@1.63.0)
npx playwright install chromium >/dev/null 2>&1 || true
[ -e node_modules ] || ln -s ../node_modules node_modules
[ -e cockpitpov/node_modules ] || ln -s ../../node_modules cockpitpov/node_modules
mkdir -p ../out
PORT=${PORT:-8831} node shot.js video ../out/s3.mp4 30 38.09
ffprobe -v error -show_entries format=duration -of csv=p=0 ../out/s3.mp4
