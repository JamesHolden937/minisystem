#!/bin/bash
# Builds the Mun's ground for the game: munGround.dll (C++, needs clang and lld) and MiniSystemMunGround.dll (C#, needs mono's csc).
# The night-shadow shader is built apart, with Unity: night/build.sh.
# Then: tools/munpqs/export.py for the maps and the config.
set -e
cd "$(dirname "$(readlink -f "$0")")"
R=../../../GameData/MiniSystem; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p $R/PluginData/Mun $R/Plugins
clang++ --target=x86_64-pc-windows-msvc -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -std=c++17 -Wno-pass-failed -nostdinc -ffreestanding -Ishim -c -o $T/g.obj munGround.cpp
lld-link /dll /nodefaultlib /entry:_DllMainCRTStartup /out:$T/munGround.dll $T/g.obj
cp $T/munGround.dll $R/PluginData/Mun/munGround.dll
M=~/kspfarm/stockref/KSP_x64_Data/Managed; G=~/KSP-Retooled/GameData
csc -nologo -target:library -optimize+ -unsafe -langversion:8 -nowarn:1701,1702 -out:$R/Plugins/MiniSystemMunGround.dll \
  -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:$M/UnityEngine.AssetBundleModule.dll -r:$G/BurstPQS/Plugins/BurstPQS.dll \
  -r:$G/Kopernicus/Plugins/Kopernicus.dll -r:$G/Kopernicus/Plugins/Kopernicus.Parser.dll MunGround.cs
echo "built $R/PluginData/Mun/munGround.dll and $R/Plugins/MiniSystemMunGround.dll"
