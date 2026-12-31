#!/bin/bash
# sheet3.sh OUT.jpg VIEW=TITLE .. : a view a row: today's ground (_now), the version before (_last), the new one (_new), with titles
cd ~/minisystem/logs/ground/game; o=$1; shift; a=(); f=; g=; l=; n=0; F=$(fc-match -f '%{file}' sans:bold)
for r in "$@"; do v=${r%%=*}; t=${r#*=}; for k in "now=Today (Parallax)" "last=Ours, before" "new=Ours, new"; do a+=(-i ${v}_${k%%=*}.png); f+="[$n]scale=1280:720,drawtext=fontfile=$F:text='$t - ${k#*=}':x=16:y=14:fontsize=30:fontcolor=white:borderw=3:bordercolor=black[a$n];"; g+="[a$n]"; l+="${l:+|}$((n%3*1280))_$((n/3*720))"; n=$((n+1)); done; done
ffmpeg -y -v error "${a[@]}" -filter_complex "$f${g}xstack=inputs=$n:layout=$l" -q:v 3 $o; ls -la $o
