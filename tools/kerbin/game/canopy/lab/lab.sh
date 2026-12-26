#!/bin/bash
# The canopy offline (Lab.cs): lab.sh bake | shoot VIEW..   VIEW = patch:x:z:height:heading:pitch:fov[:sun heading]. The Unity project is kept in $LAB_PROJECT, so only the first run is slow (25 s).
set -e
cd "$(dirname "$(readlink -f "$0")")"; U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=${LAB_PROJECT:-/tmp/canopyLab}; R=../../../../..; export LAB_OUT=$(realpath $R/logs/kerbinGame/trees) LAB_PICS=${LAB_PICS:-$(realpath $R/logs/kerbinGame/trees)}
mkdir -p $P/Assets/Editor $P/ProjectSettings; [ -f $P/ProjectSettings/ProjectVersion.txt ] || echo "m_EditorVersion: 2019.4.18f1" > $P/ProjectSettings/ProjectVersion.txt; echo "-unsafe" > $P/Assets/csc.rsp
for f in Tree.shader Bake.shader Ground.shader ../Canopy.shader; do cmp -s $f $P/Assets/$(basename $f) || cp $f $P/Assets/; done; for f in Lab.cs ../CanopyMesh.cs; do cmp -s $f $P/Assets/Editor/$(basename $f) || cp $f $P/Assets/Editor/; done
eval "$(python3 ../../config.py)"; [ "$1" = bake ] && M=Lab.Bake || { M=Lab.Shoot; shift; export LAB_VIEWS=$(IFS=,; echo "$*"); }
LD_LIBRARY_PATH=$(dirname $U)/compatlibs timeout 110 $U -batchmode -quit -projectPath $P -executeMethod $M -logFile $P/log || { grep -E "error|Exception|  at " $P/log | head -20; exit 1; }
grep -E "^LAB|hader error|Exception:" $P/log
