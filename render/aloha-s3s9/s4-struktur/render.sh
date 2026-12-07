#!/bin/bash
# Aloha 243 S4 "What still holds the airplane together?" -> ../out/s4.mp4 (1920x1080, 30 fps, 53.14 s, no audio). Run on the MacBook Pro (Metal GPU).
set -e
cd "$(dirname "$0")"
[ -d ../node_modules/three ] || (cd .. && npm i --no-save three@0.160.0 playwright@1.63.0)
npx playwright install chromium >/dev/null 2>&1 || true
[ -e node_modules ] || ln -s ../node_modules node_modules
mkdir -p ../out
PORT=${PORT:-8832} node shot.js video ../out/s4.mp4 30 53.14
ffprobe -v error -show_entries format=duration -of csv=p=0 ../out/s4.mp4
