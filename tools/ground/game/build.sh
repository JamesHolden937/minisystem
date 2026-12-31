#!/bin/bash
# build.sh [shaders] [pictures] [plugin]: the ground of the game with Unity 2019.4.18f1 (D3D11) and mono's csc -> $OUT/{Plugins,PluginData/Ground}. pictures: ../pack.py and ../lines.py first. OUT: MiniSystem folder of a COPY of the game; there is no default while this is a test
set -e
: "${OUT:?a MiniSystem folder}"; cd "$(dirname "$(readlink -f "$0")")"; O=$(realpath "$OUT"); case $O in $(realpath ~/KSP-Retooled)/*) echo "not the live game"; exit 1;; esac; mkdir -p $O/PluginData/Ground; U=~/Unity/Hub/Editor/2019.4.18f1/Editor/Unity; W="${*:-shaders pictures plugin}"
unity() { local P=${LAB:-/tmp/groundGame}/$1; mkdir -p $P/Assets/Editor $P/ProjectSettings $P/Out; echo "m_EditorVersion: 2019.4.18f1" > $P/ProjectSettings/ProjectVersion.txt; cmp -s Build.cs $P/Assets/Editor/Build.cs || cp Build.cs $P/Assets/Editor/; for f in "${@:2}"; do cmp -s $f $P/Assets/$(basename $f) || cp $f $P/Assets/; done
    rm -f $P/Out/*; WHAT=$1 LD_LIBRARY_PATH=$(dirname $U)/compatlibs timeout 280 $U -batchmode -nographics -quit -projectPath $P -buildTarget Win64 -executeMethod Build.Run -logFile $P/log || { grep -aiE "error|exception" $P/log | sort -u | head -30; return 1; }
    if grep -aiqE "shader error|compute.*: error|error CS" $P/log; then grep -aiE "shader error|error CS|: error" $P/log | sort -u; return 1; fi; cp $P/Out/$( [ $1 = pictures ] && echo pictures || echo ground ).bundle $O/PluginData/Ground/; }
for w in $W; do case $w in
    shaders) unity shaders Ground.shader Common.cginc Bend.cginc Grass.shader Tiles.compute;;
    pictures) L=../../../logs/ground; unity pictures $L/rock_a.png $L/rock_b.png $L/meadow_a.png $L/meadow_b.png $L/cliff_a.png $L/cliff_b.png $L/turf_a.png $L/turf_b.png $L/lines.png $L/meta.txt;;
    plugin) M=~/kspfarm/stockref/KSP_x64_Data/Managed; G=~/KSP-Retooled/GameData; csc -nologo -target:library -optimize+ -langversion:8 -unsafe -nowarn:1701,1702 ${TUNE:+-define:TUNE} -out:$O/Plugins/MiniSystemGround.dll -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$M/UnityEngine.AssetBundleModule.dll -r:$M/UnityEngine.PhysicsModule.dll -r:$G/000_Harmony/0Harmony.dll -r:$G/ParallaxContinued/Plugins/ParallaxContinued.dll -r:$O/Plugins/MiniSystemKerbinGround.dll -r:/usr/lib/mono/4.8-api/Facades/netstandard.dll MiniSystemGround.cs;;
esac; done; ls -la $O/PluginData/Ground $O/Plugins/MiniSystemGround.dll
