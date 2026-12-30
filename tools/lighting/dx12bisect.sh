#!/usr/bin/env bash
# dx12bisect.sh "LABEL folder folder .." .. : for each, starts the COPY on DirectX 12 without those GameData folders (aa0 = no DLSS, gs:KEY=VALUE = a GpuSaver switch, cfg:FILE = without that file), then puts them back.
set +o pipefail; cd "$(dirname "$0")"; K=~/KSP-RT; O=~/KSP-RT/.out; mkdir -p $O; echo "bisect: $# runs"
export LIGHTLAB_KSP=~/KSP-RT
for s in "$@"; do set -- $s; l=$1; shift; cp $K/settings.cfg $O/settings.cfg; cp $K/GameData/GpuSaver/PluginData/settings.cfg $O/gs.cfg
  for m in "$@"; do if [ $m = aa0 ]; then sed -i 's/^\(ANTI_ALIASING_MODE = \).*/\10/' $K/settings.cfg; elif [[ $m = gs:* ]]; then v=${m#gs:}; sed -i "s/^\(${v%%=*} = \)[^ ]*/\1${v#*=}/" $K/GameData/GpuSaver/PluginData/settings.cfg; elif [[ $m = cfg:* ]]; then mv "$K/GameData/${m#cfg:}" $O/$(basename $m).off; else mv "$K/GameData/$m" $O/ || echo "no $m"; fi; done
  ./dx12try.sh $l | tr '\n' ' '; echo; python3 lightLab.py stop >/dev/null
  for m in "$@"; do case $m in aa0|gs:*) ;; cfg:*) mv $O/$(basename $m).off "$K/GameData/${m#cfg:}";; *) mv "$O/$m" $K/GameData/;; esac; done; cp $O/settings.cfg $K/settings.cfg; cp $O/gs.cfg $K/GameData/GpuSaver/PluginData/settings.cfg
done
