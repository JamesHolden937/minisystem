#!/usr/bin/env bash
# dx12try.sh LABEL : starts the copy, waits in the main menu, loads a flight; says how far it came before the graphics driver reported a fault. Logs in logs/lighting/dx12/LABEL.*. Leaves the game running.
set +o pipefail; O=~/minisystem/logs/lighting/dx12; cd "$(dirname "$0")"; export LIGHTLAB_KSP=~/KSP-RT LIGHTLAB_API=${LIGHTLAB_API:-d3d12}
python3 lightLab.py stop >/dev/null; rm -f $O/$1.vkd3d; export VKD3D_LOG_FILE=$O/$1.vkd3d VKD3D_DEBUG=${VKD3D_DEBUG:-err}; t=$(date '+%F %T')
bad(){ journalctl -k --since "$t" --no-pager | grep -c 'Xid'; }
step(){ local n=$1; shift; timeout 100 "$@" > $O/$l.$n 2>&1 & local p=$!; while kill -0 $p 2>/dev/null; do sleep 1; [ $(bad) = 0 ] || { kill $p 2>/dev/null; break; }; done; wait $p 2>/dev/null; local r=$?; sleep 1; [ $(bad) = 0 ] && [ $r = 0 ] && return 0; echo "$l: FAILED at $n (driver faults $(bad), exit $r)"; cp ~/KSP-RT/KSP.log $O/$l.log; exit 1; }
l=$1; step boot python3 lightLab.py boot; step menu sleep 8; step flight python3 start.py; step fly python3 lightLab.py do call name=GpuProbe.frames seconds=5
cp ~/KSP-RT/KSP.log $O/$l.log; echo "$l: ok, $(tail -1 $O/$l.flight)"
