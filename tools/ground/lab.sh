#!/bin/bash
# Lab.cs in Unity: LAB_SHOTS=.. LAB_TIME=.. lab.sh -> logs/ground/NAME.png. The project is kept in $LAB_PROJECT, so only the first run is slow. First: pack.py, grass.py, patches by ../kerbin/game/canopy/lab/patch.py
set -e
cd "$(dirname "$(readlink -f "$0")")"; U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=${LAB_PROJECT:-/tmp/groundLab}; export LAB_GAME=${LAB_GAME:-$HOME/KSP-Retooled} LAB_OUT=$(realpath ../../logs/ground) LAB_PATCH=$(realpath ../../logs/kerbinGame/trees)
mkdir -p $P/Assets/Editor $P/ProjectSettings; [ -f $P/ProjectSettings/ProjectVersion.txt ] || echo "m_EditorVersion: 2019.4.18f1" > $P/ProjectSettings/ProjectVersion.txt
for f in Ground.shader Ground.cginc Blades.shader; do cmp -s $f $P/Assets/$f || cp $f $P/Assets/; done; for f in Lab.cs Pics.cs; do cmp -s $f $P/Assets/Editor/$f || cp $f $P/Assets/Editor/; done
LD_LIBRARY_PATH=$(dirname $U)/compatlibs timeout ${LAB_LIMIT:-110} $U -batchmode -quit -projectPath $P -executeMethod ${LAB_DO:-Lab.Run} -logFile $P/log || { grep -aE "error|Exception|  at " $P/log | head -20; exit 1; }
grep -aE "^LAB|hader error|Exception:" $P/log
