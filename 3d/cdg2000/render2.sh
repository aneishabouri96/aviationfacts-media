#!/bin/bash
# usage: render2.sh shot [shot...]  -- each shot: beauty and depth/haze pass in separate processes (RAM)
cd /home/user/cdg
for s in "$@"; do
  HAZE_STAGE=beauty NOSAVE=1 python3 shots_test.py out/cdg2000_runway.blend /home/user/concorde_in/concorde_af.blend out $s > /tmp/r_$s.log 2>&1 || echo "beauty fail $s"
  HAZE_STAGE=depth GRASS=${GRASS_DEPTH:-none} NOSAVE=1 python3 shots_test.py out/cdg2000_runway.blend /home/user/concorde_in/concorde_af.blend out $s >> /tmp/r_$s.log 2>&1 || echo "depth fail $s"
  ffmpeg -loglevel error -y -i out/shot_$s.png -vf "format=rgb24,lut3d=/home/user/cdg/grade_A2_doku_kontrast.cube,vignette=PI/5,noise=alls=3:allf=u,scale=1600:-1" -q:v 3 out/g_$s.jpg
done
