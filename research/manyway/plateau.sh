#!/bin/sh
export NT_LIGHT=1 HH=256 DIMS=256,128,512,256 NT_DAMP=0.5 NT_RIVERS=13 NT_ROUNDS=5
run() { echo "== $1"; shift; env "$@" ./nturnL2 t3n.txt $STEPS netWide33.bin | grep --line-buffered "round [0-9]:\|moved" | sed 's/.*most one seat//' | cut -c1-110; }
STEPS=300 run "A base 300 steps mix .5 trem .005" NT_MIX=0.5 NT_TREM=0.005
STEPS=300 run "C mix .25" NT_MIX=0.25 NT_TREM=0.005
STEPS=300 run "D trem 0" NT_MIX=0.5 NT_TREM=0
STEPS=600 run "B 600 steps" NT_MIX=0.5 NT_TREM=0.005
echo "== done"
