#!/bin/bash
# usage: run.sh probe|final   renders sequentially, log.txt has times
cd "$(dirname "$0")"
B=blender; command -v blender >/dev/null || B=/Applications/Blender.app/Contents/MacOS/Blender
JOBS="glider-snatch:11:0.2 glider-snatch:12a:0.4 glider-snatch:12b:0.45 glider-snatch:12c:0.3
b17-all-american:A:0.8 b17-all-american:B:0.2 b17-all-american:C:0.45
p51-zwei-piloten:5b:0.35 p51-zwei-piloten:11:0.5 p51-zwei-piloten:12b:0.5
skyhook:10:0.4 skyhook:11:0.4 skyhook:12:0.2 skyhook:13:0.4 skyhook:19:0.6 skyhook:15:0.4
v1-fluegelspitze:1a:0.5 v1-fluegelspitze:1b:0.5 v1-fluegelspitze:4a:0.5 v1-fluegelspitze:8b:0.5 v1-fluegelspitze:9b:0.5 v1-fluegelspitze:10:0.5 v1-fluegelspitze:11:0.5 v1-fluegelspitze:12:0.5 v1-fluegelspitze:13a:0.5 v1-fluegelspitze:13b:0.5 v1-fluegelspitze:14:0.5"
mkdir -p out
for j in $JOBS; do IFS=: read x s t <<<"$j"
  [ -n "$ONLY" ] && ! echo " $ONLY " | grep -q " $x:$s " && continue
  a=$(date +%s)
  if [ "$1" = probe ]; then
    (cd $x && $B -b -P scenes.py -- $s frames12 $t) > out/$x-$s-probe.txt 2>&1; r=$?
    cp $x/render/probe${s}_kontakt.png out/$x-$s-probe.png 2>/dev/null || r="$r KEIN-KONTAKTBOGEN"
  else
    (cd $x && $B -b -P scenes.py -- $s eevee) > out/$x-$s-final.txt 2>&1; r=$?
    ffmpeg -v error -y -framerate 30 -i $x/render/s$s/f_%04d.png -vf "scale=out_color_matrix=bt709:out_range=tv" -c:v libx264 -preset slow -crf 10 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 out/$x-$s.mp4 || r="$r FFMPEG-FEHLER"
    r="$r $(ls $x/render/s$s | wc -l) Bilder"
  fi
  echo "$(date +%H:%M:%S) $1 $x $s rc=$r $(( $(date +%s)-a )) s" | tee -a out/log.txt
done
