#!/bin/bash
# Kerbin from scratch, about 9 minutes: climate and rivers shape each other's land (two rounds), then waves, coast rules, the whole planet, checks. Logs: logs/procKerbin/*.txt
set -eo pipefail
cd "$(dirname "$0")/../.."; P=.venv/bin/python; T=tools/kerbin; L=logs/procKerbin
say() { echo "$(date +%H:%M:%S) $*"; }
for r in 1 2; do say "climate, rivers: round $r"; $P $T/climate.py > $L/climate.txt; $P $T/rivers.py > $L/rivers.txt; done
say "waves, coast rules"; $P $T/waves.py > $L/waves.txt; $P $T/planet.py > $L/planet.txt
say "the whole planet"; $P $T/whole.py all | tee $L/whole.txt
say "checks"; $P $T/checkWhole.py | tee $L/checkWhole.txt
say "done"
