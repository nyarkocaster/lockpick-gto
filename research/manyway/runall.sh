#!/bin/sh
export HH=256 DIMS=256,128,512,256 NT_WARM=1 NT_DAMP=0.5 NT_FRESHGRADE=1 NT_RIVERS=13
for sp in held_2_0 held_2_1 held_3_0 held_3_1 t3n; do echo "== $sp"; NT_ROUNDS=3 ./nturnc1 $sp.txt 300 netALLw.bin | grep --line-buffered -v "showdown share" | grep --line-buffered "gains alone\|gives up\|differs"; done
echo "== held_4_0"; NT_ROUNDS=2 NT_TNB=1 NT_TKR=0 ./nturnc1 held_4_0.txt 220 netALLw.bin | grep --line-buffered -v "showdown share" | grep --line-buffered "gains alone\|gives up\|differs"
echo "== done"
