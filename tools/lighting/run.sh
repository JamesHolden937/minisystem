#!/bin/bash
# run.sh OUT.jpg "VIEW:EL[:pitch=..] .." LOOK.. : ab.py, then the views' sheets under each other
o=$1; v=$2; shift 2; cd "$(dirname "$0")"; timeout 150 python3 ab.py "$v" "$@" | grep -v '^ *$'; d=~/minisystem/logs/lighting/ab; a=(); f=""; g=""; n=0
for x in $v; do IFS=: read -r p e _ <<<"$x"; a+=(-i $d/$p$e.jpg); f+="[$n]scale=1280:-1[a$n];"; g+="[a$n]"; n=$((n+1)); done
[ $n = 1 ] && f+="[a0]copy" || f+="${g}vstack=$n"; ffmpeg -y -v error "${a[@]}" -filter_complex "$f" $o
