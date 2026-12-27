#!/bin/bash
# Rebuilds KerbinProbe (kerbinWest.py build) with kscale1 stopped, starts the instance again and waits for its main menu (about 40 s). INSTANCE (kscale1)
set -e; cd "$(dirname "$(readlink -f "$0")")/../.."; I=${INSTANCE:-kscale1}; kspfarm stop $I | tail -1; INSTANCE=$I python3 tools/farm/kerbinWest.py build; said=$(kspfarm start $I --no-wait ${FLAGS:-} 2>&1) || { echo "$said" | tail -1; exit 1; }
for i in $(seq 60); do sleep 3; if kspfarm do $I status 2>/dev/null | grep -q "scene: MAINMENU"; then echo "menu after $((3 * i)) s"; exit 0; fi; done; echo "no menu after 180 s"; exit 1
