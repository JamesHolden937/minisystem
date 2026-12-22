#!/bin/bash
# Builds MiniSystemCloudHaze.dll into GameData/MiniSystem/Plugins (or $OUT). TUNE=1 adds the FarmAgent command `CloudHaze.set`
# (kspfarm do NAME call CloudHaze.set strength=.. grey=.. sunLow=.. sunHigh=.. altLow=.. altHigh=.. nearPath=..): for the farm only.
set -e
cd "$(dirname "$(readlink -f "$0")")"
OUT=${OUT:-../../GameData/MiniSystem/Plugins/MiniSystemCloudHaze.dll}
M=~/kspfarm/stockref/KSP_x64_Data/Managed
G=~/KSP-Retooled/GameData
mkdir -p "$(dirname "$OUT")"
mcs -target:library -optimize+ -nowarn:1701,1702 ${TUNE:+-define:TUNE} -out:"$OUT" \
  -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll \
  -r:$G/000_Harmony/0Harmony.dll -r:$G/Scatterer/Scatterer.dll CloudHaze.cs
echo "built $OUT"
