#!/bin/sh
for k in "$@"; do python3 refeat.py ./nturn22 dp22_$k.bin dp_$k.txt > convd_$k.log 2>&1; done
