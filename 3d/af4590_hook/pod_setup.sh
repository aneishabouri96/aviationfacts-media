#!/bin/bash
# RunPod (Ubuntu jammy, NVIDIA GPU): install Blender 5.3, clone the public repo, build the base scene. Run detached; log in /w/setup.log
set -x
mkdir -p /w && cd /w
apt-get update -qq && apt-get install -y -qq libxkbcommon0 libsm6 libxi6 libxxf86vm1 libxrender1 libxfixes3 libgl1 libegl1 xz-utils git > /dev/null
for v in 5.3.1 5.3.0; do
  [ -x /w/blender/blender ] && break
  curl -fsSL -o b.tar.xz https://download.blender.org/release/Blender5.3/blender-$v-linux-x64.tar.xz && mkdir -p blender && tar -xf b.tar.xz -C blender --strip-components=1 && rm b.tar.xz
done
/w/blender/blender -v | head -1
[ -d repo ] || git clone --depth 1 -b claude/project-thread-oioq51 https://github.com/aneishabouri96/aviationfacts-media repo
cd repo && git pull -q; cd 3d/cdg2000/data && gunzip -kf roads.json.gz; cd ..
NO_FAR=1 NO_APRON=1 CITY_DIR=$PWD/data ORTHO_DIR=$PWD/ortho /w/blender/blender -b --python-use-system-env --python runway26r.py -- /w/base5.blend > /w/base.log 2>&1
ls -la /w/base5.blend && echo SETUP_DONE
