#!/bin/bash
# Builds MiniSystemCloudAccum.dll and cloudaccum.bundle (the shader for D3D11, Unity 2019.4.18f1, about 30 s) into GameData/MiniSystem, or OUT=dir
set -e
cd "$(dirname "$(readlink -f "$0")")"; O=$(realpath ${OUT:-../../GameData/MiniSystem}); mkdir -p $O/Plugins $O/PluginData; M=~/kspfarm/stockref/KSP_x64_Data/Managed
csc -nologo -target:library -optimize+ -langversion:8 -nowarn:1701,1702 -out:$O/Plugins/MiniSystemCloudAccum.dll -r:$M/Assembly-CSharp.dll -r:$HOME/KSP-Retooled/GameData/000_Harmony/0Harmony.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$M/UnityEngine.AssetBundleModule.dll CloudAccum.cs
U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; P=$(mktemp -d); trap 'rm -rf "$P"' EXIT; mkdir -p $P/Assets/Editor $P/ProjectSettings $P/Out; cp CloudAccum.shader $P/Assets/; echo "m_EditorVersion: 2019.4.18f1" > $P/ProjectSettings/ProjectVersion.txt
sed 's/canopy.bundle/cloudaccum.bundle/; s/Canopy.shader/CloudAccum.shader/' ../kerbin/game/canopy/Build.cs > $P/Assets/Editor/Build.cs
LD_LIBRARY_PATH="$(dirname "$U")/compatlibs" timeout 280 "$U" -batchmode -nographics -quit -projectPath $P -buildTarget Win64 -executeMethod Build.Run -logFile $P/log || { tail -40 $P/log; exit 1; }
if grep -iE "shader error|error CS" $P/log; then exit 1; fi
cp $P/Out/cloudaccum.bundle $O/PluginData/; ls -la $O/PluginData/cloudaccum.bundle $O/Plugins/MiniSystemCloudAccum.dll
