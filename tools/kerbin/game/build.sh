#!/bin/bash
# Builds our Kerbin's plugins: kerbinGround.dll (C++, needs clang and lld), MiniSystemKerbinGround.dll and MiniSystemKerbinTrees.dll (C#, need mono's csc). The canopy's shader is built
# apart, with Unity: canopy/build.sh. OUT=dir builds somewhere else than GameData/MiniSystem. Maps and config: export.py.
set -e
cd "$(dirname "$(readlink -f "$0")")"
R=${OUT:-../../../GameData/MiniSystem}; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p $R/PluginData/Kerbin $R/Plugins
# All loops marked ERO_IVDEP must run 8 points an instruction. To see: add -Rpass-missed=loop-vectorize and drop -Wno-pass-failed. Only this Windows target tells: for Linux clang leaves the noise one point at a time
clang++ --target=x86_64-pc-windows-msvc -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -std=c++17 -Wno-pass-failed -nostdinc -ffreestanding -Ishim -c -o $T/g.obj kerbinGround.cpp
lld-link /dll /nodefaultlib /entry:_DllMainCRTStartup /out:$T/kerbinGround.dll $T/g.obj; cp --remove-destination $T/kerbinGround.dll $R/PluginData/Kerbin/
M=~/kspfarm/stockref/KSP_x64_Data/Managed; G=~/KSP-Retooled/GameData; U="-r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll"
C="csc -nologo -target:library -optimize+ -unsafe -langversion:8 -nowarn:1701,1702,0649,0169"
$C -out:$R/Plugins/MiniSystemKerbinGround.dll $U -r:$M/UnityEngine.AssetBundleModule.dll -r:$M/UnityEngine.ImageConversionModule.dll -r:$G/BurstPQS/Plugins/BurstPQS.dll -r:$G/Kopernicus/Plugins/Kopernicus.dll -r:$G/Kopernicus/Plugins/Kopernicus.Parser.dll KerbinGround.cs KerbinIce.cs canopy/CanopyMesh.cs
$C -out:$R/Plugins/MiniSystemKerbinTrees.dll $U -r:$R/Plugins/MiniSystemKerbinGround.dll -r:$G/ParallaxContinued/Plugins/ParallaxContinued.dll -r:$G/000_Harmony/0Harmony.dll -r:/usr/lib/mono/4.8-api/Facades/netstandard.dll KerbinTrees.cs KerbinSpeed.cs
echo "built kerbinGround.dll, MiniSystemKerbinGround.dll, MiniSystemKerbinTrees.dll"
