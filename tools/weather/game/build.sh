#!/bin/bash
# Builds the weather plugin: weather.dll (C++, clang and lld), MiniSystemWeather.dll (C#, mono's csc), weather.bundle (Weather.shader, Unity 2019.4; skipped if newer than the shader). Data files: maps.py.
# -fstrict-aliasing: clang leaves it off for this target, and then no loop runs 8 at a time (42 ms a step instead of 9). OUT=dir builds somewhere else than GameData/MiniSystem. TUNE=1 adds commands for the farm (Weather.state, .set, .dump): never install that build in the live game.
set -e
cd "$(dirname "$(readlink -f "$0")")"; R=${OUT:-../../../GameData/MiniSystem}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; D=$R/PluginData/Weather; mkdir -p "$D" "$R/Plugins"
clang++ --target=x86_64-pc-windows-msvc -fstrict-aliasing -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -std=c++17 -Wno-pass-failed -nostdinc -ffreestanding -Ishim -c -o $T/w.obj weatherDll.cpp
lld-link /dll /nodefaultlib /entry:_DllMainCRTStartup /out:$T/weather.dll $T/w.obj; cp --remove-destination $T/weather.dll "$D/"
M=~/kspfarm/stockref/KSP_x64_Data/Managed; G=~/KSP-Retooled/GameData
csc -nologo -target:library -optimize+ -unsafe -langversion:8 -nowarn:1701,1702,0649,0169 ${TUNE:+-define:TUNE} -out:$T/MiniSystemWeather.dll -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$M/UnityEngine.AssetBundleModule.dll \
  -r:$G/000_Harmony/0Harmony.dll -r:$G/EnvironmentalVisualEnhancements/Plugins/Atmosphere.dll -r:$G/EnvironmentalVisualEnhancements/Plugins/Utils.dll -r:/usr/lib/mono/4.8-api/Facades/netstandard.dll Weather.cs
cp --remove-destination $T/MiniSystemWeather.dll "$R/Plugins/"      # a new file, never written over: a running game reads the old one on, and crashed (2026-12-27)
if [ Weather.shader -nt "$D/weather.bundle" ]; then
  U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=$T/p; mkdir -p "$P/Assets/Editor" "$P/ProjectSettings" "$P/Out"; cp Weather.shader "$P/Assets/"; echo "m_EditorVersion: 2019.4.18f1" > "$P/ProjectSettings/ProjectVersion.txt"
  sed 's/canopy.bundle/weather.bundle/; s|"Assets/Canopy.shader", "Assets/Ice.shader"|"Assets/Weather.shader"|' ../../kerbin/game/canopy/Build.cs > "$P/Assets/Editor/Build.cs"
  LD_LIBRARY_PATH="$(dirname "$U")/compatlibs" timeout 280 "$U" -batchmode -nographics -quit -projectPath "$P" -buildTarget Win64 -executeMethod Build.Run -logFile "$P/log" || { tail -40 "$P/log"; exit 1; }
  if grep -iE "shader error|error CS" "$P/log"; then exit 1; fi; grep -iE "shader warning" "$P/log" | sort -u | head -5 || true; cp "$P/Out/weather.bundle" "$D/"
fi
ls -la "$D" "$R/Plugins/MiniSystemWeather.dll" | awk '{print $5, $9}'
# the library is tried under Wine every time: a fault in it takes the whole game down
[ -e "$D/sim.bin" ] || { echo "no sim.bin in $D: weather.dll not tested"; exit 0; }
DIR=$(realpath "$D") "$(realpath ../../..)/.venv/bin/python" testDll.py > "$T/test" || { echo "ERROR: weather.dll fails testDll.py; do not start the game with it"; exit 1; }; head -2 "$T/test"
