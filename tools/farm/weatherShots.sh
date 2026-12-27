#!/bin/bash
# weatherShots.sh OUT.png LAT LON H:PITCH[:HEADING[:DIST]].. : pictures from those heights (m), one under the other
cd "$(dirname "$(readlink -f "$0")")/../.."; P=~/krpcLab/.venv/bin/python; T=tools/farm/weatherTour.py; o=$1 la=$2 lo=$3; shift 3; d=$(mktemp -d); n=()
for v in "$@"; do IFS=: read -r h p hd ds <<< "$v"; $P $T at $la $lo $h > /dev/null; sleep 3; $P $T shot $d/$h.png $p ${ds:-60} ${hd:-90}; n+=("$d/$h.png"); done
.venv/bin/python - "$o" "${n[@]}" <<'P'
import sys
from PIL import Image
a = [Image.open(f).convert("RGB").resize((1066, 600)) for f in sys.argv[2:]]; o = Image.new("RGB", (1066, 600 * len(a))); [o.paste(x, (0, 600 * i)) for i, x in enumerate(a)]; o.save(sys.argv[1])
P
rm -r "$d"
