#!/bin/bash
# Aloha 243 complete rough cut (S1-S9, ~8:02). Run on the MacBook Pro: bash render/aloha-s3s9/build-all.sh
# Output: render/aloha-s3s9/out/aloha243-${NAME:-rohfassung-v1}.mp4 (master) + preview/aloha243-${NAME:-rohfassung-v1}-teil{1..4}.mp4 (each <25 MB for the chat)
set -e
cd "$(dirname "$0")"
mkdir -p out preview
[ -f ../aloha-s1s2/out/cut.mp4 ] || bash ../aloha-s1s2/build.sh
if [ "$ONLY" = "none" ]; then echo "reusing all scene renders"
elif [ -n "$ONLY" ]; then bash s5-s8-grafik/render.sh $ONLY   # e.g. ONLY="S5 S6 S7": re-render only these, reuse the rest from out/
else bash s3-moment/render.sh; bash s4-struktur/render.sh; bash s5-s8-grafik/render.sh; bash s9-antwort/render.sh; fi
cd out
FFS=ffmpeg; [ -x /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg ] && FFS=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg
ffmpeg -v error -y -i ../../aloha-s1s2/out/cut.mp4 -i s3.mp4 -i s4.mp4 -i s5.mp4 -i s6.mp4 -i s7.mp4 -i s8.mp4 -i s9.mp4 -i s9_end.mp4 -filter_complex \
"[0:v][1:v][2:v][3:v][4:v][5:v][6:v][7:v][8:v]concat=n=9:v=1:a=0,fps=30,format=yuv420p[v]" -map "[v]" -c:v libx264 -crf 16 -preset medium cut-all.mp4
$FFS -v error -y -i cut-all.mp4 -i ../ton/mix-full.wav -vf "scale=in_color_matrix=bt709:in_range=tv,format=rgb24,subtitles=../ton/subs-full.ass:fontsdir=../ton/fonts,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
 -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
 -c:a aac -b:a 192k -shortest aloha243-${NAME:-rohfassung-v1}.mp4
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 aloha243-${NAME:-rohfassung-v1}.mp4); echo "master duration $D"
# chat preview: 4 parts of ~2 min, 1080p, ~1.4 Mbit/s video
P=$(python3 -c "print($D/4)")
for i in 0 1 2 3; do
  S=$(python3 -c "print($P*$i)")
  ffmpeg -v error -y -ss $S -t $P -i aloha243-${NAME:-rohfassung-v1}.mp4 -c:v libx264 -b:v 1400k -maxrate 1600k -bufsize 3000k -preset slow -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 128k ../preview/aloha243-${NAME:-rohfassung-v1}-teil$((i+1)).mp4
done
ls -la ../preview
