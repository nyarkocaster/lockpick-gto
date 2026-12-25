#!/usr/bin/env python3
"""Harvest river starts from Lockpick's exact three-player engine (street export on neural-pilot) into network records."""
import sys, os, json, random, subprocess, shutil, time, numpy as np
exec(open('/home/claude/nway/gen.py').read().split("def make_range(")[0])   # CLASSES (score, combos), TOTAL
R = "23456789TJQKA"; S = "cdhs"
def cname(combos):
    (x, y) = combos[0]; a, b = x // 4, y // 4; hi, lo = max(a, b), min(a, b)
    if a == b: return R[a] * 2
    return R[hi] + R[lo] + ("s" if x % 4 == y % 4 else "o")
NAMES = [(cname(c), len(c)) for _, c in CLASSES]
PAIRS = [(x, y) for x in range(52) for y in range(x + 1, 52)]
CLI = "/home/claude/np/cli/target/release/pontiac"
def rng_range(rng):
    top = rng.uniform(0.05, 0.20); cut = rng.uniform(0, 0.03) if rng.random() < 0.3 else 0.0; out = []; seen = 0
    for name, n in NAMES:
        frac = seen / TOTAL; seen += n
        if cut <= frac <= top and not (rng.random() < 0.08): out.append(name)
    return ",".join(out)
def main():
    w, count, outfile = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; tmp = f"/home/claude/nway/hv{w}"; nrec = 0
    for i in range(count):
        rng = random.Random(9973 * w + 101 * i + 7); t0 = time.time()
        cards = rng.sample(range(52), 4); board = "".join(R[c // 4] + S[c % 4] for c in cards)
        spr = float(np.exp(rng.uniform(np.log(1.0), np.log(10.0)))); pot = 10.0; names = ["SB", "BB", "BTN"]
        spot = {"players": names, "stacks_bb": {n: round(pot * spr, 2) for n in names}, "pot_bb": pot, "board": board,
                "ranges": {n: rng_range(rng) for n in names},
                "bet_tree": {"turn": {"bet": [0.33, 0.75], "raise": ["60%"]}, "river": {"bet": [0.33, 0.75], "raise": ["60%"]}, "max_raises": 2, "allin_spr": 1.0},
                "target_exploitability_pct": 0.15, "max_seconds": 400, "threads": 1}
        if rng.random() < 0.25: spot["folded"] = [rng.choice(names)]
        json.dump(spot, open(tmp + ".json", "w")); shutil.rmtree(tmp + "_ex", ignore_errors=True)
        r = subprocess.run([CLI, "solve", tmp + ".json", "-o", tmp + ".out.json", "--export-rivers", tmp + "_ex", "--export-keep", "500", "--export-seed", str(i)], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(tmp + "_ex/index.json"): print("skipped", i, r.stderr[-200:].replace("\n", " "), flush=True); continue
        idx = json.load(open(tmp + "_ex/index.json")); st = np.fromfile(tmp + "_ex/starts.bin", "<f4").reshape(-1, 6, 1326); kept = 0
        for rec in idx["records"]:
            ins = [p for p in range(3) if rec["in_hand"][p]]; beh = [rec["behind_bb"][p] for p in ins]
            if len(ins) < 2 or max(beh) - min(beh) > 1e-6 or min(beh) <= 1e-6: continue
            if min(rec["range_left"][p] for p in ins) < 0.02: continue
            wts = st[rec["n"], :3]; vals = st[rec["n"], 3:]; bd = [R.index(c[0]) * 4 + S.index(c[1]) for c in rec["board"]]
            with open(tmp + ".rs", "w") as f:
                f.write(f"{len(ins)} {rec['pot_bb']} {beh[0]}\n" + " ".join(map(str, bd[:4])) + "\n"); vl = []
                for p in ins:
                    hs = np.nonzero(wts[p] > 0)[0]; f.write(f"{len(hs)}\n" + "".join(f"{PAIRS[h][0]} {PAIRS[h][1]} {wts[p][h]:.6g}\n" for h in hs))
                    vl.append(" ".join("-1e9" if np.isnan(vals[p][h]) else f"{vals[p][h]:.6g}" for h in hs))
                f.write(str(bd[4]) + "\n" + "\n".join(vl) + "\n")
            subprocess.run(["/home/claude/nway/nturn_rec", tmp + ".rs", "0"], env=dict(os.environ, NT_REC=outfile), stdout=subprocess.DEVNULL); kept += 1
        nrec += kept; sol = json.load(open(tmp + ".out.json"))
        print(f"worker {w} spot {i}: stack {spr:.1f} pots, {'two' if 'folded' in spot else 'three'} players, solve {sol.get('exploitability_pct')}% in {time.time()-t0:.0f}s, starts kept {kept} of {len(idx['records'])}, total {nrec}", flush=True)
main()
