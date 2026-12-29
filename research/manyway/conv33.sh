#!/bin/sh
for f in "$@"; do python3 refeat.py ./nturn33 n33_$f.bin $f.txt > c33_$f.log 2>&1; done
