#!/bin/bash
# Aloha 243 S9 "The answer" -> ../out/s9.mp4 (1920x1080, 30 fps, 113.57 s = master 'len', no audio) and
# ../out/s9_end.mp4 (18.0 s: 3 s outro + 15 s end screen, which the master len does NOT cover; scene-local 113.57-131.57).
# Run on the MacBook Pro (Metal GPU). Pure SVG page, no models needed. Same page, two passes (shot.js start-time arg).
# To append the outro/end screen once the master timeline has the extra 18 s: ffmpeg concat ../out/s9.mp4 + ../out/s9_end.mp4.
set -e
cd "$(dirname "$0")"
[ -d ../node_modules/playwright ] || (cd .. && npm i --no-save three@0.160.0 playwright@1.63.0)
npx playwright install chromium >/dev/null 2>&1 || true
[ -e node_modules ] || ln -s ../node_modules node_modules
mkdir -p ../out
PORT=${PORT:-8839} node shot.js video ../out/s9.mp4 30 113.57
PORT=${PORT:-8839} node shot.js video ../out/s9_end.mp4 30 131.57 113.57
ffprobe -v error -show_entries format=duration -of csv=p=0 ../out/s9.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 ../out/s9_end.mp4
