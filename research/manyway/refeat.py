#!/usr/bin/env python3
"""Recompute network records from kept raw river starts. Usage: refeat.py program out.bin raw1.txt [raw2.txt ...]"""
import sys, os, subprocess
prog, out, files = sys.argv[1], sys.argv[2], sys.argv[3:]; tmp = out + ".tmp"; n = 0
if os.path.exists(out): os.remove(out)
for f in files:
    for chunk in open(f).read().split("#END\n"):
        if not chunk.strip(): continue
        open(tmp, "w").write(chunk); subprocess.run([prog, tmp, "0"], env=dict(os.environ, NT_REC=out), stdout=subprocess.DEVNULL); n += 1
print("starts", n, "bytes", os.path.getsize(out))
