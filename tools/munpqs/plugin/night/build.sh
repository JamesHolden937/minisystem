#!/bin/bash
# Compiles NightShadow.shader for the game (D3D11) with Unity 2019.4.18f1, in a throwaway project -> GameData/MiniSystem/PluginData/Mun/night.bundle
set -e
cd "$(dirname "$(readlink -f "$0")")"; HERE=$PWD; U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=$(mktemp -d); trap 'rm -rf "$P"' EXIT
mkdir -p "$P/Assets/Editor" "$P/ProjectSettings" "$P/Out"; cp NightShadow.shader "$P/Assets/"; cp Build.cs "$P/Assets/Editor/"; echo "m_EditorVersion: 2019.4.18f1" > "$P/ProjectSettings/ProjectVersion.txt"
export LD_LIBRARY_PATH="$(dirname "$U")/compatlibs"          # this editor wants the old libgconf
timeout 280 "$U" -batchmode -nographics -quit -projectPath "$P" -buildTarget Win64 -executeMethod Build.Run -logFile "$P/log" || { tail -40 "$P/log"; exit 1; }
grep -iE "shader error|error CS" "$P/log" && exit 1
mkdir -p ../../../../GameData/MiniSystem/PluginData/Mun; cp "$P/Out/night.bundle" ../../../../GameData/MiniSystem/PluginData/Mun/; ls -la ../../../../GameData/MiniSystem/PluginData/Mun/night.bundle
