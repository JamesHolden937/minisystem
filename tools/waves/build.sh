#!/bin/bash
# build.sh KEYSTONE_DLL: WindProbe.dll into logs/waves/bin
set -e; cd "$(dirname "$0")"; M=~/kspfarm/stockref/KSP_x64_Data/Managed; mkdir -p ../../logs/waves/bin
csc -nologo -target:library -langversion:8 -out:../../logs/waves/bin/WindProbe.dll -r:$M/Assembly-CSharp.dll -r:$M/UnityEngine.dll -r:$M/UnityEngine.CoreModule.dll -r:"$1" WindProbe.cs
