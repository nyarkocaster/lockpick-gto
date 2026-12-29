"""Converts the old test starts (test33\\raw0.txt, raw1.txt pieces) into test33\\old.bin with nturn33.exe."""
import os, glob, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, "test33"); out = os.path.join(T, "old.bin"); tmp = out + ".tmp"
if os.path.exists(out): os.remove(out)
env = dict(os.environ, NT_REC=out); n = 0
for f in sorted(glob.glob(os.path.join(T, "raw*.txt"))):
    chunk = []
    for line in open(f, "rb"):
        if line.strip() == b"#END":
            open(tmp, "wb").writelines(chunk); subprocess.run([os.path.join(HERE, "nturn33.exe"), tmp, "0"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000); chunk = []; n += 1
        else: chunk.append(line)
if os.path.exists(tmp): os.remove(tmp)
print(n, "starts", os.path.getsize(out), "bytes")
