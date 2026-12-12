#!/bin/bash
# Gimli teaser Short (1080x1920, 47 s) on the MacBook Pro (Metal). Run from render/gimli-film/.
set -e
PAGE=short.html VPW=1080 VPH=1920 W=1080 H=1920 node shot.js video raw-short.mp4 30 47
ffmpeg -loglevel error -y -i raw-short.mp4 -i gimli-short-ton.wav -c:v copy -c:a aac -b:a 256k -shortest gimli-short-1080x1920.mp4
ffmpeg -loglevel error -y -i gimli-short-1080x1920.mp4 -vf scale=720:1280 -c:v libx264 -crf 27 -preset medium -c:a aac -b:a 128k gimli-short-720.mp4
ls -la gimli-short-*.mp4
