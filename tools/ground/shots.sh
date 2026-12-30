#!/bin/bash
# The test views: shots.sh VIEWS OPTIONS.. -> logs/ground/VIEW_OPTIONS.png; views m2 m30 m300 r2 r30 r300
declare -A V=([m2]=hill:-2260:4479:1.7:40:12:60 [m30]=hill:-2260:4479:30:40:25:50 [m300]=hill:-2260:4479:300:40:20:50 [r2]=side:-4684:-4602:1.7:4:-5:60:38:40 [r30]=side:-4684:-4602:30:4:10:50:38:40 [r300]=side:-4684:-4602:300:50:12:50:38:5)
l=; for v in $1; do for o in "${@:2}"; do l+="${v}_${o//+/-}=${V[$v]}=$o,"; done; done; [ -n "$TIME" ] && LAB_TIME=$l || LAB_SHOTS=$l; export LAB_TIME LAB_SHOTS; exec "$(dirname "$(readlink -f "$0")")"/lab.sh
