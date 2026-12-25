#!/usr/bin/env python3
"""Solve random turn spots in full and keep every river start as a training record (ranges from real play)."""
import sys, os, random, subprocess, time, numpy as np
sys.argv_keep = sys.argv; exec(open('/home/claude/nway/gen.py').read().split("def one(")[0])   # CLASSES, make_range pieces
def turn_range(rng, board, lo, hi):
    top = rng.uniform(lo, hi); cut = rng.uniform(0, 0.03) if rng.random() < 0.3 else 0.0; noisy = rng.random() < 0.5; out = {}; seen = 0
    for score, combos in CLASSES:
        frac = seen / TOTAL; seen += len(combos)
        if frac < cut or frac > top: continue
        w = rng.uniform(0.25, 1.0) if (noisy and rng.random() < 0.35) else 1.0
        for (x, y) in combos:
            if x in board or y in board: continue
            out[(min(x, y), max(x, y))] = w
    return out
def spot(rng, n, path, lo, hi):
    while True:
        board = rng.sample(range(52), 4); ranges = [turn_range(rng, board, lo, hi) for _ in range(n)]
        if all(len(r) >= 30 for r in ranges): break
    spr = float(np.exp(rng.uniform(np.log(1.2), np.log(10.0))))
    with open(path, "w") as f:
        f.write(f"{n} 100 {100*spr:.3f}\n" + " ".join(map(str, board)) + "\n")
        for r in ranges:
            hs = sorted(r); f.write(f"{len(hs)}\n" + "".join(f"{x} {y} {r[(x,y)]:.3f}\n" for x, y in hs))
def main():
    w, shards, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    plan = [(2, 10, 300, 0.05, 0.30, {}), (3, 4, 220, 0.05, 0.15, {}), (4, 1, 200, 0.04, 0.09, {"NT_TNB": "1", "NT_TKR": "0"})]
    for s in range(shards):
        rng = random.Random(104729 * w + 37 * s + 11); t0 = time.time()
        for n, count, steps, lo, hi, extra in plan:
            for _ in range(count):
                p = f"/home/claude/nway/tt{w}.spot"; spot(rng, n, p, lo, hi)
                subprocess.run(["./nturn_gen", p, str(steps)], env=dict(os.environ, NT_DUMP=out, NT_RIVERS="13", **extra), stdout=subprocess.DEVNULL, check=True)
        print(f"worker {w} shard {s} done in {time.time()-t0:.0f}s, file {os.path.getsize(out)/1e6:.0f} MB", flush=True)
main()
