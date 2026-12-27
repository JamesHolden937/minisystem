#!/bin/bash
# Compiles Canopy.shader for the game (D3D11) with Unity 2019.4.18f1, in a throwaway project, and makes its pictures from the
# photographed trees (crowns.py; first lab/mu.py and lab/lab.sh bake) -> GameData/MiniSystem/PluginData/Kerbin/, or OUT=dir
set -e
cd "$(dirname "$(readlink -f "$0")")"; HERE=$PWD; U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=$(mktemp -d); trap 'rm -rf "$P"' EXIT
mkdir -p "$P/Assets/Editor" "$P/ProjectSettings" "$P/Out"; cp Canopy.shader Ice.shader "$P/Assets/"; cp Build.cs "$P/Assets/Editor/"; echo "m_EditorVersion: 2019.4.18f1" > "$P/ProjectSettings/ProjectVersion.txt"
export LD_LIBRARY_PATH="$(dirname "$U")/compatlibs"          # this editor wants the old libgconf
timeout 280 "$U" -batchmode -nographics -quit -projectPath "$P" -buildTarget Win64 -executeMethod Build.Run -logFile "$P/log" || { tail -40 "$P/log"; exit 1; }
grep -iE "shader error|error CS" "$P/log" && exit 1
O=${OUT:-../../../../GameData/MiniSystem}/PluginData/Kerbin; mkdir -p "$O"; cp "$P/Out/canopy.bundle" "$O/"; ls -la "$O/canopy.bundle"
../../../../.venv/bin/python crowns.py "$O"
