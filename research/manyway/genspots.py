#!/usr/bin/env python3
"""Random turn spots for the light solver, 2 to 6 players, in the research spot format. Usage: genspots.py SEED COUNT OUTDIR [players]"""
import sys, random, os, math
seed, count, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; fixed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
R = "23456789TJQKA"
def score(a, b, suited):   # rough preflop strength of a holding class (a >= b are rank indices)
    hi = [0,1,1.5,2,2.5,3,3.5,4,4.5,5,6,7,8,10][a+1] if False else {12:10,11:8,10:7,9:6}.get(a, (a+2)/2.0)
    if a == b: return max(2*hi, 5)
    s = hi + (2 if suited else 0); gap = a - b - 1
    s -= [0,1,2,4,5][min(gap,4)]
    if gap <= 1 and a < 10: s += 1
    return s
classes = []
for a in range(13):
    for b in range(a+1):
        if a == b: classes.append((score(a,b,False), a, b, 'p'))
        else: classes.append((score(a,b,True), a, b, 's')); classes.append((score(a,b,False), a, b, 'o'))
classes.sort(key=lambda x: -x[0])
def combos(a, b, k):
    if k == 'p': return [(a*4+x, a*4+y) for x in range(4) for y in range(x+1,4)]
    if k == 's': return [(a*4+x, b*4+x) for x in range(4)]
    return [(a*4+x, b*4+y) for x in range(4) for y in range(4) if x != y]
os.makedirs(out, exist_ok=True); rnd = random.Random(seed)
for i in range(count):
    n = fixed or rnd.choices([2,3,4,5], [15,50,25,10])[0]
    board = rnd.sample(range(52), 4); spr = math.exp(rnd.uniform(math.log(0.7), math.log(8))); pot = 100.0
    lines = [f"{n} {pot} {pot*spr:.1f}", " ".join(map(str, board))]
    for p in range(n):
        while True:
            top = rnd.uniform(0.06, 0.5); edge = rnd.uniform(0.02, 0.12); cut = rnd.uniform(0, 0.06) if rnd.random() < 0.35 else 0
            hands = []; seen = 0
            for (_, a, b, k) in classes:
                cs = combos(a, b, k); frac = seen / 1326.0; seen += len(cs)
                w = rnd.uniform(0, 0.5) if frac < cut else 1.0 if frac <= top - edge else 1.0 - 0.9*(frac-(top-edge))/(2*edge) if frac <= top + edge else 0.0
                w *= rnd.uniform(0.6, 1.0)
                if rnd.random() < 0.05: w = 0
                if w < 0.05: continue
                for (x, y) in cs:
                    if x in board or y in board: continue
                    hands.append((min(x,y), max(x,y), w))
            if len(hands) >= 30: break
        hands.sort(); lines.append(str(len(hands))); lines += [f"{x} {y} {w:.2f}" for x, y, w in hands]
    open(os.path.join(out, f"s{seed}_{i:04d}_{n}.txt"), "w").write("\n".join(lines) + "\n")
