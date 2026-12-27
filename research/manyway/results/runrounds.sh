#!/bin/sh
for sp in held_2_1 held_3_1 t3n; do echo "== $sp"; NT_WARM=1 NT_DAMP=0.5 NT_ROUNDS=4 NT_RIVERS=13 ./nturnc $sp.txt 300 netRZs.bin | grep -v "showdown share" | grep "gains alone\|gives up" | cut -c1-200; done
echo "== held_4_0"; NT_WARM=1 NT_DAMP=0.5 NT_ROUNDS=4 NT_TNB=1 NT_TKR=0 NT_RIVERS=13 ./nturnc held_4_0.txt 220 netRZs.bin | grep -v "showdown share" | grep "gains alone\|gives up" | cut -c1-200
echo "== done"
