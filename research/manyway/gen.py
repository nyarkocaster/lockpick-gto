#!/usr/bin/env python3
"""Make river examples for 2 to 6 players: random board, ranges and stack depth, solved by nvec."""
import sys, os, random, subprocess, numpy as np, time
R = "23456789TJQKA"
def chen(a, b, suited):
    pts = {12: 10, 11: 8, 10: 7, 9: 6}
    hi, lo = max(a, b), min(a, b); s = pts.get(hi, (hi + 2) / 2)
    if a == b: return max(5, 2 * s)
    if suited: s += 2
    gap = hi - lo - 1; s -= {0: 0, 1: 1, 2: 2, 3: 4}.get(gap, 5)
    if gap <= 1 and hi < 10: s += 1
    return s
CLASSES = []  # (score, list of combos)
for a in range(13):
    for b in range(a + 1):
        if a == b: CLASSES.append((chen(a, b, False), [(a*4+x, b*4+y) for x in range(4) for y in range(x+1, 4)]))
        else:
            CLASSES.append((chen(a, b, True), [(b*4+x, a*4+x) for x in range(4)]))
            CLASSES.append((chen(a, b, False), [(b*4+x, a*4+y) for x in range(4) for y in range(4) if x != y]))
CLASSES.sort(key=lambda c: -c[0])
TOTAL = sum(len(c[1]) for c in CLASSES)
IDX = {}
k = 0
for x in range(52):
    for y in range(x + 1, 52): IDX[(x, y)] = k; k += 1
def make_range(rng, board):
    top = rng.uniform(0.08, 0.5); cut = rng.uniform(0, 0.06) if rng.random() < 0.3 else 0.0
    noisy = rng.random() < 0.5; out = {}; seen = 0
    for score, combos in CLASSES:
        frac = seen / TOTAL; seen += len(combos)
        if frac < cut or frac > top: continue
        w = 1.0
        if noisy and rng.random() < 0.35: w = rng.uniform(0.25, 1.0)
        for (x, y) in combos:
            if x in board or y in board: continue
            out[(min(x, y), max(x, y))] = w
    return out
def one(rng, n, tmp, steps):
    while True:
        board = rng.sample(range(52), 5); ranges = [make_range(rng, board) for _ in range(n)]
        if all(len(r) >= 40 for r in ranges): break
    spr = float(np.exp(rng.uniform(np.log(0.3), np.log(8.0)))); pot = 100.0
    with open(tmp + ".spot", "w") as f:
        f.write(f"{n} {pot} {pot*spr:.3f}\n" + " ".join(map(str, board)) + "\n")
        for r in ranges:
            hs = sorted(r); f.write(f"{len(hs)}\n" + "".join(f"{x} {y} {r[(x,y)]:.3f}\n" for x, y in hs))
    env = dict(os.environ, NV_OUT=tmp + ".out", NV_SWITCH=str(steps), NV_QUIET="1", OMP_NUM_THREADS="1")
    subprocess.run(["./nvec_lab", tmp + ".spot", str(steps), "1"], env=env, stdout=subprocess.DEVNULL, check=True)
    lines = open(tmp + ".out").read().split("\n")
    gain = float(lines[0]); rg = np.zeros((n, 1326), np.float32); val = np.zeros((n, 1326), np.float32); ev = np.zeros(n, np.float32)
    for p in range(n):
        parts = lines[1 + p].split(); ev[p] = float(parts[0]); hs = sorted(ranges[p])
        for i, h in enumerate(hs): rg[p, IDX[h]] = ranges[p][h]; val[p, IDX[h]] = float(parts[1 + i])
    return dict(n=n, board=np.array(board, np.int8), spr=np.float32(spr), ranges=rg, values=val, ev=ev, gain=np.float32(gain))
def main():
    worker, shards, outdir = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    plan = [(2, int(sys.argv[4]), 150), (3, int(sys.argv[5]), 250), (4, int(sys.argv[6]), 220)]
    if len(sys.argv) > 7: plan.append((5, int(sys.argv[7]), 150))
    if len(sys.argv) > 8: plan.append((6, int(sys.argv[8]), 150))
    os.makedirs(outdir, exist_ok=True); tmp = f"{outdir}/tmp{worker}"
    for s in range(shards):
        rng = random.Random(1000003 * worker + s); t0 = time.time(); ex = []
        for n, count, steps in plan:
            for _ in range(count): ex.append(one(rng, n, tmp, steps))
        np.save(f"{outdir}/w{worker}_s{s:03d}.npy", np.array(ex, dtype=object), allow_pickle=True)
        print(f"worker {worker} shard {s} done in {time.time()-t0:.0f}s", flush=True)
main()
