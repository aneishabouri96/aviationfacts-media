#!/bin/bash
# Gimli v3 final render on the MacBook Pro (Metal). Run from render/gimli-film/.
set -e
DUR=$(python3 -c "import json;print(round(max(x['end'] for x in json.load(open('timing.json')))+3.5,2))")
node shot.js video raw-v3b.mp4 30 $DUR
ffmpeg -loglevel error -y -i raw-v3b.mp4 -i gimli-ton-v3.wav -c:v copy -c:a aac -b:a 256k -shortest gimli-v3b-1080p.mp4
ffmpeg -loglevel error -y -i gimli-v3b-1080p.mp4 -vf scale=1280:720 -c:v libx264 -crf 30 -preset medium -c:a aac -b:a 128k gimli-v3b-720p.mp4
ls -la gimli-v3b-*.mp4
