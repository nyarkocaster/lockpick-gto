#!/bin/sh
export NT_LIGHT=1 NT_WHERE=1 HH=256 DIMS=256,128,512,256 NT_DAMP=0.5 NT_MIX=0.5 NT_TREM=0.005 NT_RIVERS=13 NT_ROUNDS=3
echo "== turn 300, river 600"; NT_OSTEPS=600 ./nturnL2 t3n.txt 300 netWide33.bin | grep "round [0-9]:\|node 1:" | sed 's/.*most one seat//' | cut -c1-120
echo "== turn 600, river 300"; NT_OSTEPS=300 ./nturnL2 t3n.txt 600 netWide33.bin | grep "round [0-9]:\|node 1:" | sed 's/.*most one seat//' | cut -c1-120
echo "== done"
