#!/bin/bash
# Builds MiniSystemLight.dll (mono's csc) and light.bundle (the shader for D3D11, with Unity 2019.4.18f1, about 30 s; skipped if newer than the shader) into GameData/MiniSystem, or OUT=dir
set -e
cd "$(dirname "$(readlink -f "$0")")"; O=$(realpath ${OUT:-../../GameData/MiniSystem}); mkdir -p $O/Plugins $O/PluginData; M=~/kspfarm/stockref/KSP_x64_Data/Managed; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
csc -nologo -target:library -optimize+ -langversion:8 -nowarn:1701,1702 -out:$T/MiniSystemLight.dll -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$M/UnityEngine.AssetBundleModule.dll -r:$HOME/KSP-Retooled/GameData/TUFX/Plugins/TUFX.dll Light.cs
cp --remove-destination $T/MiniSystemLight.dll $O/Plugins/
if [ Light.shader -nt $O/PluginData/light.bundle ]; then
  U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=$T/p; mkdir -p $P/Assets/Editor $P/ProjectSettings $P/Out; cp Light.shader $P/Assets/; echo "m_EditorVersion: 2019.4.18f1" > $P/ProjectSettings/ProjectVersion.txt
  sed 's/canopy.bundle/light.bundle/; s|"Assets/Canopy.shader", "Assets/Ice.shader"|"Assets/Light.shader"|' ../kerbin/game/canopy/Build.cs > $P/Assets/Editor/Build.cs
  LD_LIBRARY_PATH="$(dirname "$U")/compatlibs" timeout 280 "$U" -batchmode -nographics -quit -projectPath $P -buildTarget Win64 -executeMethod Build.Run -logFile $P/log || { tail -40 $P/log; exit 1; }
  if grep -iE "shader error|error CS" $P/log; then exit 1; fi; grep -iE "shader warning" $P/log | sort -u | head || true; cp --remove-destination $P/Out/light.bundle $O/PluginData/
fi
ls -la $O/PluginData/light.bundle $O/Plugins/MiniSystemLight.dll
