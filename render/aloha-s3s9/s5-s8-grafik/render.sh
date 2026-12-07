#!/bin/bash
# Aloha 243 S5-S8 (graphics/photo page) -> ../out/s5.mp4 s6.mp4 s7.mp4 s8.mp4 (1920x1080, 30 fps, no audio). Run on the MacBook Pro.
# Usage: bash render.sh            (all four)    |   bash render.sh S6 S8   (only these)
# Scene lengths (master-timing.json): S5 59.85 · S6 48.82 · S7 35.68 · S8 38.85  (30 fps -> 1796 / 1465 / 1070 / 1166 frames)
# S6: the page renders the flat placeholders S6_speed (5.4-14.6) and S6_roll (23.6-31.6); they are replaced frame-exact
#     by the 3D renders from ../s6-landung-3d (A approach 276 frames at frame 162, B+C touchdown/rollout 240 frames at frame 708).
set -e
cd "$(dirname "$0")"
[ -d ../node_modules/three ] || (cd .. && npm i --no-save three@0.160.0 playwright@1.63.0)
npx playwright install chromium >/dev/null 2>&1 || true
[ -e node_modules ] || ln -s ../node_modules node_modules
mkdir -p ../out
export PORT=${PORT:-8841}
SCENES="$*"; [ -n "$SCENES" ] || SCENES="S5 S6 S7 S8"
len(){ case $1 in S5) echo 59.85;; S6) echo 48.82;; S7) echo 35.68;; S8) echo 38.85;; esac; }
for S in $SCENES; do
  s=$(echo "$S" | tr 'S' 's')
  if [ "$S" = "S6" ]; then
    Q="?scene=S6" node shot.js video ../out/s6_graphics.mp4 30 48.82
    bash ../s6-landung-3d/render.sh
    ffmpeg -v error -y -i ../out/s6_graphics.mp4 -i ../out/s6_3d_A.mp4 -i ../out/s6_3d_BC.mp4 -filter_complex \
"[0:v]split=3[x1][x2][x3];\
[x1]trim=start_frame=0:end_frame=162,setpts=PTS-STARTPTS[g1];\
[x2]trim=start_frame=438:end_frame=708,setpts=PTS-STARTPTS[g2];\
[x3]trim=start_frame=948,setpts=PTS-STARTPTS[g3];\
[1:v]trim=end_frame=276,setpts=PTS-STARTPTS[a];[2:v]trim=end_frame=240,setpts=PTS-STARTPTS[b];\
[g1][a][g2][b][g3]concat=n=5:v=1:a=0,fps=30,format=yuv420p[v]" -map "[v]" \
      -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 ../out/s6.mp4
  else
    Q="?scene=$S" node shot.js video ../out/$s.mp4 30 $(len $S)
  fi
  echo "$s.mp4: $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 ../out/$s.mp4) frames"
done
