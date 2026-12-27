#!/bin/bash
# Builds the canopy's and the ice's shaders apart and hands them to the running game (KerbinProbe.shader), no restart. INSTANCE (kscale1)
set -e; cd "$(dirname "$(readlink -f "$0")")/../.."; O=$PWD/logs/kerbinGame/shader; mkdir -p "$O"; OUT=$O bash tools/kerbin/game/canopy/build.sh 2>&1 | grep -iE "error|bundle"; kspfarm do ${INSTANCE:-kscale1} call KerbinProbe.shader file=$O/PluginData/Kerbin/canopy.bundle
