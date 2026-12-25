#!/usr/bin/env python3
"""Add plain-computation features to finished shards (showdown shares and strength percentiles)."""
import sys, os, glob, subprocess, numpy as np
D = "/home/claude/nway/data"; tmp = f"{D}/ftmp{sys.argv[1]}"
PAIRS = [(x, y) for x in range(52) for y in range(x + 1, 52)]
for f in sorted(x for x in glob.glob(D + f"/w{sys.argv[1]}_s*.npy") if ".feat" not in x):
    out = f.replace(".npy", ".feat"); 
    if os.path.exists(out + ".npy"): continue
    ex = np.load(f, allow_pickle=True); res = []
    for e in ex:
        n = int(e["n"]); rg = e["ranges"]; idxs = [np.nonzero(rg[p])[0] for p in range(n)]
        with open(tmp + ".spot", "w") as g:
            g.write(f"{n} 100 {100*float(e['spr']):.3f}\n" + " ".join(str(int(c)) for c in e["board"]) + "\n")
            for p in range(n): g.write(f"{len(idxs[p])}\n" + "".join(f"{PAIRS[i][0]} {PAIRS[i][1]} {rg[p][i]:.3f}\n" for i in idxs[p]))
        subprocess.run(["./nvec_feat", tmp + ".spot", "0"], env=dict(os.environ, NV_FEAT=tmp + ".f", OMP_NUM_THREADS="1"), stdout=subprocess.DEVNULL, check=True)
        ft = np.zeros((n, 1326, 5), np.float32)
        for p, line in enumerate(open(tmp + ".f").read().strip().split("\n")): ft[p, idxs[p]] = np.array(line.split(), np.float32).reshape(-1, 5)
        res.append(ft)
    np.save(out, np.array(res, dtype=object), allow_pickle=True)
    print("features", f, flush=True)
