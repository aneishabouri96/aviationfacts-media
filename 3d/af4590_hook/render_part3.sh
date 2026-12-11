#!/bin/bash
# AF4590 part 3 shots, final 1080p. usage: BLENDER=/path/to/blender BASE=base5.blend CONC=concorde_af.blend OUT=out_dir ./render_part3.sh [shot ...]
# Frames already rendered are skipped, so the script can be stopped and restarted. Scene: 30 fps, frame 0 = lift-off 16:43:22.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
B=${BLENDER:-blender}; OUT=${OUT:-$HERE/out_part3}; mkdir -p "$OUT"
export QUALITY=final CONCORDE_BLEND=$CONC FIRE_VDB=$HERE/sim_seq/fluid_noise_0110.vdb FIRE_SEQ=1 SEQ_START=-390 SIM_DENS=4.5 GLOW_STR=0.8 SIM_FLAME=14
# name  camera  first last  extra-env
SHOTS=(
"eng2     CAM_eng2      -1800 -1650 SAMPLES=32"
"gear     CAM_gear      -1533 -1353 SAMPLES=32"
"rollside CAM_rollside  -680  -530  SAMPLES=32"
"burst    CAM_burst     -393  -381  SLOW=6 BOUNCE=1000 SAMPLES=32 VSTEP=6"
"ignite   CAM_ignite    -385  -235  SAMPLES=32 VSTEP=6"
"drift    CAM_drift     -150  0     SAMPLES=32 VSTEP=6"
"chase    CAM_chase     1161  1335  SAMPLES=32 VSTEP=6"
"front    CAM_front     1335  1515  SAMPLES=32 VSTEP=6"
"town     CAM_town      1695  1830  SAMPLES=32 VSTEP=6"
"gonesse  CAM_gonesse   1905  2049  SAMPLES=32 VSTEP=6"
)
want=" ${*:-all} "
for row in "${SHOTS[@]}"; do
  set -- $row; name=$1; camn=$2; a=$3; b=$4; shift 4
  [[ "$want" == " all " || "$want" == *" $name "* ]] || continue
  mkdir -p "$OUT/$name"
  echo "== $name $camn $a..$b $*"
  env "$@" ANIM="$camn $a $b $OUT/$name/f_" NOSAVE=1 "$B" -b --python-use-system-env --python "$HERE/hook.py" -- "${BASE}" "$OUT/hook_tmp.blend" > "$OUT/$name.log" 2>&1 || echo "FAIL $name"
done
