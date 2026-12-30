#!/bin/bash
# Builds MiniSystemLight.dll (mono's csc) into GameData/MiniSystem, or OUT=dir
set -e
cd "$(dirname "$(readlink -f "$0")")"; O=$(realpath ${OUT:-../../GameData/MiniSystem}); M=~/kspfarm/stockref/KSP_x64_Data/Managed; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
csc -nologo -target:library -optimize+ -langversion:8 -nowarn:1701,1702 -out:$T/MiniSystemLight.dll -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$HOME/KSP-Retooled/GameData/TUFX/Plugins/TUFX.dll Light.cs
cp --remove-destination $T/MiniSystemLight.dll $O/Plugins/; ls -la $O/Plugins/MiniSystemLight.dll
