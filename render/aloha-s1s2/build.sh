#!/bin/bash
# Aloha 243 preview 0:00-1:12 (S1 cabin + S2 story with 3 exterior inserts). Run on the MacBook Pro (Metal GPU).
# Usage: bash build.sh   -> out/aloha-s1s2-vorschau.mp4
set -e
cd "$(dirname "$0")"
[ -d node_modules/three ] || npm i --no-save three@0.160.0 playwright@1.63.0
npx playwright install chromium >/dev/null 2>&1 || true
for d in s1 s2 ext; do [ -e $d/node_modules ] || ln -s ../node_modules $d/node_modules; done
mkdir -p out
FPS=30
(cd s1  && node shot.js video ../out/s1.mp4 $FPS 11.0)
(cd s2  && node shot.js video ../out/s2.mp4 $FPS 61.5)
(cd ext && Q="?shot=crew"   node shot.js video ../out/x1.mp4 $FPS 9.4)
(cd ext && Q="?shot=sideL"  node shot.js video ../out/x2.mp4 $FPS 4.8)
(cd ext && Q="?shot=cruise" node shot.js video ../out/x3.mp4 $FPS 9.7)
cd out
FFS=ffmpeg; [ -x /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg ] && FFS=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg   # needs libass for subtitles
# S2 timeline: A-C 0-18.2 | X1 crew 9.4 | D-F 27.6-47.0 | X2 sideL 4.8 | X3 cruise 9.7
ffmpeg -v error -y -i s1.mp4 -i s2.mp4 -i x1.mp4 -i x2.mp4 -i x3.mp4 -filter_complex \
"[1:v]trim=0:18.2,setpts=PTS-STARTPTS[a];[1:v]trim=27.6:47.0,setpts=PTS-STARTPTS[b];\
[0:v][a][2:v][b][3:v][4:v]concat=n=6:v=1:a=0,fps=30,format=yuv420p[v]" -map "[v]" -c:v libx264 -crf 16 -preset medium cut.mp4
$FFS -v error -y -i cut.mp4 -i ../ton/mix.wav -vf "subtitles=../ton/subs.ass:fontsdir=../ton/fonts" \
 -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
 -c:a aac -b:a 192k -shortest aloha-s1s2-vorschau.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 aloha-s1s2-vorschau.mp4
