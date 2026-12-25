#!/bin/sh
# $1 = program, $2 = weights
for sp in held_2_0 held_2_1 held_3_0 held_3_1 t3n; do echo "== $sp"; NT_RIVERS=13 $1 $sp.txt 300 $2 | grep -A2 "graded in the full game" | grep -v "^--" | cut -c1-190; done
echo "== held_4_0"; NT_TNB=1 NT_TKR=0 NT_RIVERS=13 $1 held_4_0.txt 220 $2 | grep -A2 "graded in the full game" | grep -v "^--" | cut -c1-190
