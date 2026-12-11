#!/bin/bash
# Gimli v2 full render on the MacBook Pro (Metal). Run from render/gimli-film/.
set -e
DUR=$(python3 -c "import json;print(round(max(x['end'] for x in json.load(open('timing.json')))+3.5,2))")
node shot.js video raw-v2.mp4 30 $DUR
ffmpeg -loglevel error -y -i raw-v2.mp4 -i gimli-ton-v2.wav -c:v copy -c:a aac -b:a 256k -shortest gimli-v2-1080p.mp4
ffmpeg -loglevel error -y -i gimli-v2-1080p.mp4 -vf scale=1280:720 -c:v libx264 -crf 30 -preset medium -c:a aac -b:a 128k gimli-v2-720p.mp4
ls -la gimli-v2-*.mp4
