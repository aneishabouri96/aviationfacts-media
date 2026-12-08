#!/bin/bash
# Aloha 243 Endfassung v2 (8.12.): re-renders only what changed, reuses the rest from out/.
# Changed: S1 (debris stream + passengers brace), S3 (debris out of the open cabin), S8 (photo credit Jon Proctor),
# S9 (new ending: S9_10 longer + S9_11 over the end screen, s9 119.4 s + s9_end 18 s), new ton/mix-full.wav + subs-full.ass.
# Run on the MacBook Pro: bash render/aloha-s3s9/rebuild-v2.sh   -> out/aloha243-endfassung-v2.mp4
set -e
cd "$(dirname "$0")"
S12=../aloha-s1s2
for f in s2.mp4 x1.mp4 x2.mp4 x3.mp4; do [ -f $S12/out/$f ] || { echo "missing $S12/out/$f -> full S1/S2 build"; bash $S12/build.sh; break; }; done
[ -e $S12/s1/node_modules ] || ln -s ../node_modules $S12/s1/node_modules
(cd $S12/s1 && node shot.js video ../out/s1.mp4 30 14.5)
(cd $S12/out && ffmpeg -v error -y -i s1.mp4 -i s2.mp4 -i x1.mp4 -i x2.mp4 -i x3.mp4 -filter_complex \
"[1:v]trim=0:18.2,setpts=PTS-STARTPTS[a];[1:v]trim=27.6:47.0,setpts=PTS-STARTPTS[b];\
[0:v][a][2:v][b][3:v][4:v]concat=n=6:v=1:a=0,fps=30,format=yuv420p[v]" -map "[v]" -c:v libx264 -crf 16 -preset medium cut.mp4)
bash s3-moment/render.sh
bash s5-s8-grafik/render.sh S8
bash s9-antwort/render.sh
ONLY=none NAME=${NAME:-endfassung-v2} bash build-all.sh
# one-file chat preview (<25 MB, 960x540) for the thread
cd out && N=${NAME:-endfassung-v2} && ffmpeg -v error -y -i aloha243-$N.mp4 -vf scale=960:540 -c:v libx264 -preset fast -b:v 320k -pass 1 -an -f mp4 /dev/null && ffmpeg -v error -y -i aloha243-$N.mp4 -vf scale=960:540 -c:v libx264 -preset fast -b:v 320k -pass 2 -c:a aac -b:a 64k -movflags +faststart ../preview/aloha243-$N-komplett-chat.mp4 && ls -la ../preview/aloha243-$N-komplett-chat.mp4
