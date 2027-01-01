"""Many-way theory: makes training records from the research solver's own river solves (theory chat, 1 January 2027).
Usage: python run_self.py WORKER
Loop: make a random turn spot with 2 to 5 players, solve it with the memory-light solver (turn by showdown share, then one
correction round), and append a record for every river start, river card and seat, thin lines included, to self_w<WORKER>.bin.
Version 3: board, players left and stack depth are drawn from real turn starts (real_shapes.txt, counted from hand histories; four and five players drawn more often than they occur); three spots in four start from the network.
Stops when a file named self_stop3 exists. One line per spot goes to self_w<WORKER>.log."""
import sys, os, random, math, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); w = int(sys.argv[1])
def score(a, b, suited):
    hi = {12: 10, 11: 8, 10: 7, 9: 6}.get(a, (a + 2) / 2.0)
    if a == b: return max(2 * hi, 5)
    s = hi + (2 if suited else 0); gap = a - b - 1; s -= [0, 1, 2, 4, 5][min(gap, 4)]
    if gap <= 1 and a < 10: s += 1
    return s
classes = []
for a in range(13):
    for b in range(a + 1):
        if a == b: classes.append((score(a, b, False), a, b, 'p'))
        else: classes.append((score(a, b, True), a, b, 's')); classes.append((score(a, b, False), a, b, 'o'))
classes.sort(key=lambda x: -x[0])
def combos(a, b, k):
    if k == 'p': return [(a * 4 + x, a * 4 + y) for x in range(4) for y in range(x + 1, 4)]
    if k == 's': return [(a * 4 + x, b * 4 + x) for x in range(4)]
    return [(a * 4 + x, b * 4 + y) for x in range(4) for y in range(4) if x != y]
def spot(rnd):
    n = rnd.choices([2, 3, 4, 5], [10, 35, 35, 20])[0]
    sh = rnd.choice(SHAPES[n]); spr = sh[0]; board = list(sh[1:]); pot = 100.0   # a real turn start: stack behind in pots, and the board
    narrow = n >= 4 or rnd.random() < 0.4; lines = [f"{n} {pot} {pot * spr:.1f}", " ".join(map(str, board))]
    for p in range(n):
        while True:
            top = rnd.uniform(0.05, 0.16) if narrow else rnd.uniform(0.12, 0.5 if n == 2 else 0.35); edge = rnd.uniform(0.0, 0.03) if narrow else rnd.uniform(0.02, 0.12); cut = rnd.uniform(0, 0.06) if rnd.random() < 0.35 else 0
            hands = []; seen = 0
            for (_, a, b, k) in classes:
                cs = combos(a, b, k); frac = seen / 1326.0; seen += len(cs)
                if frac < cut: wt = rnd.uniform(0, 0.5)
                elif frac <= top - edge: wt = 1.0
                elif frac <= top + edge: wt = 1.0 - 0.9 * (frac - (top - edge)) / (2 * edge)
                else: wt = 0.0
                if not narrow: wt *= rnd.uniform(0.6, 1.0)
                if rnd.random() < 0.05: wt = 0
                if wt < 0.05: continue
                for (x, y) in cs:
                    if x in board or y in board: continue
                    hands.append((min(x, y), max(x, y), wt))
            if len(hands) >= 30: break
        hands.sort(); lines.append(str(len(hands))); lines += [f"{x} {y} {wt:.2f}" for x, y, wt in hands]
    return n, spr, narrow, "\n".join(lines) + "\n"
SHAPES = {2: [], 3: [], 4: [], 5: []}
for line in open(os.path.join(HERE, "real_shapes.txt")):
    t = line.split()
    if len(t) == 6: SHAPES[int(t[0])].append((float(t[1]),) + tuple(int(x) for x in t[2:]))
log = os.path.join(HERE, f"self_w{w}.log"); done = sum(1 for _ in open(log)) if os.path.exists(log) else 0
out = os.path.join(HERE, f"self_w{w}.bin"); tmp = os.path.join(HERE, f"self_w{w}_spot.txt")
i = done
while not os.path.exists(os.path.join(HERE, "self_stop3")):
    rnd = random.Random(1000003 * (w + 1) + i); n, spr, narrow, text = spot(rnd); open(tmp, "w").write(text)
    usenet = rnd.random() < 0.75
    env = dict(os.environ, NT_LIGHT="1", NT_RECOUT=out, NT_THINMIN="0.0002", NT_HMIN="0", HH="256", DIMS="256,128,512,256",
               NT_DAMP="0.5", NT_MIX="0.5", NT_TREM="0.005", NT_RIVERS="13", NT_ROUNDS="1")
    if not usenet: env["NT_NONET"] = "1"
    if n >= 4: env.update(NT_TNB="1", NT_TKR="0")
    size0 = os.path.getsize(out) if os.path.exists(out) else 0; t0 = time.time()
    r = subprocess.run([os.path.join(HERE, "nturnL.exe"), tmp, "150" if n <= 3 else "120", os.path.join(HERE, "netWide33.bin")], env=env, capture_output=True, text=True, creationflags=0x08000000)
    gains = [l.split("gains alone ")[1].split("%")[0] for l in r.stdout.splitlines() if "gains alone" in l]
    size1 = os.path.getsize(out) if os.path.exists(out) else 0
    open(log, "a").write(f"spot {i} players {n} stack {spr:.2f} pots {'narrow' if narrow else 'wide'} start {'network' if usenet else 'share'} gain by round {' '.join(gains) or 'none'} {time.time() - t0:.0f}s bytes added {size1 - size0} exit {r.returncode}\n")
    i += 1
