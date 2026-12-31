#!/bin/bash
# sheet.sh OUT.jpg COLUMNS NAME.. : pictures of logs/ground/game side by side
cd ~/minisystem/logs/ground/game; o=$1; c=$2; shift 2; a=(); f=; g=; l=; n=0; for x in "$@"; do a+=(-i $x.png); f+="[$n]scale=960:540[a$n];"; g+="[a$n]"; l+="${l:+|}$((n%c*960))_$((n/c*540))"; n=$((n+1)); done; ffmpeg -y -v error "${a[@]}" -filter_complex "$f${g}xstack=inputs=$n:layout=$l" $o
