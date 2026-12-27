#!/bin/sh
# $@ = worker ids, run one after another
for k in "$@"; do python3 refeat.py ./nturn22 rzb22_$k.bin rzb_$k.txt > conv_$k.log 2>&1; done
