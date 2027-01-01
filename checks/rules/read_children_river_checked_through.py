# Reads the folder written by children_river_checked_through.py and prints the splits behind the narrower rules:
# by strength of hand, by kind of hand with nothing, by river card, by flop, by how much of the range has nothing, by stack to pot.
# usage: read_children_river_checked_through.py <folder of JSON>
import json, glob, sys, statistics as st, collections
R = "23456789TJQKA"
rows = []
def grp(eq): return 'nothing' if eq < 0.10 else 'weak' if eq < 1/3 else 'middling' if eq < 2/3 else 'strong' if eq < 0.9 else 'best'
def straight_draw(hr, br):  # four to a straight using at least one hole card, on the given board ranks
    have = set(hr) | set(br); best = 0
    for lo in range(-1, 9):
        win = set(range(lo, lo + 5)); w = {12 if x == -1 else x for x in win}
        if len(w & have) >= 4 and (w & set(hr)) and len(w & set(br)) < 4: return True
    return False
def made_straight(hr, br):
    have = set(hr) | set(br)
    for lo in range(-1, 9):
        w = {12 if x == -1 else x for x in range(lo, lo + 5)}
        if w <= have: return True
    return False
for f in sorted(glob.glob(sys.argv[1] + "/*.json")):
    rec = json.load(open(f))
    if rec.get("error"): continue
    flop = rec["flop"]; fr = sorted([R.index(flop[i]) for i in (0, 2, 4)], reverse=True); fs = [flop[i] for i in (1, 3, 5)]
    ftex = {"paired": len(set(fr)) < 3, "suits": len(set(fs)), "high": "ace or king high" if fr[0] >= 11 else "queen to nine high" if fr[0] >= 7 else "low"}
    for t in rec["turns"]:
        b4 = t["board"]; r4 = [R.index(b4[i]) for i in (0, 2, 4, 6)]; s4 = [b4[i] for i in (1, 3, 5, 7)]
        for rv in t["rivers"]:
            if "error" in rv: continue
            rc = rv["river"]; rr, rs = R.index(rc[0]), rc[1]; n = rv["sb"]; fq = n["freq"]
            bet = sum(v for k, v in fq.items() if k != "check"); big = fq.get("bet1", 0) + fq.get("allin", 0)
            if rr in r4: kind = "pairs the board"
            elif s4.count(rs) == 2: kind = "brings a third card of a suit"
            elif s4.count(rs) >= 3: kind = "brings a fourth card of a suit"
            elif rr > max(r4): kind = "higher than the board"
            else: kind = "a low card that changes little"
            g = collections.defaultdict(lambda: [0.0, 0.0, 0.0]); air = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
            for h, (c, eq, ev, fr_, aev) in n["cls"].items():
                b = sum(v for k, v in fr_.items() if k != "check"); bg = fr_.get("bet1", 0) + fr_.get("allin", 0)
                x = g[grp(eq)]; x[0] += c; x[1] += c * b; x[2] += c * bg
                if eq < 0.10:
                    hr = [R.index(h[0]), R.index(h[1])]; br5 = r4 + [rr]
                    paired = hr[0] == hr[1] or hr[0] in br5 or hr[1] in br5
                    tags = ["a pair that cannot win" if paired else ("ace high" if max(hr) == 12 else "king or queen high" if max(hr) >= 10 else "jack high or lower")]
                    if not paired: tags.append("missed a straight draw" if straight_draw(hr, r4) and not made_straight(hr, br5) else "never had a straight draw")
                    if not paired: tags.append("suited" if h.endswith("s") else "offsuit")
                    for tg in tags: y = air[tg]; y[0] += c; y[1] += c * b; y[2] += c * bg
            tot = sum(v[0] for v in g.values())
            bys = {}
            for size in ("bet0.5", "bet1"):
                allc = sum(c * fr_.get(size, 0) for h, (c, eq, ev, fr_, aev) in n["cls"].items()); airc = sum(c * fr_.get(size, 0) for h, (c, eq, ev, fr_, aev) in n["cls"].items() if eq < 0.10)
                lowc = sum(c * fr_.get(size, 0) for h, (c, eq, ev, fr_, aev) in n["cls"].items() if eq < 1/3)
                bys[size] = (airc / allc, lowc / allc) if allc > 0.02 * tot else (None, None)
            allb = sum(c * sum(v for k, v in fr_.items() if k != "check") for h, (c, eq, ev, fr_, aev) in n["cls"].items()); airb = sum(c * sum(v for k, v in fr_.items() if k != "check") for h, (c, eq, ev, fr_, aev) in n["cls"].items() if eq < 0.10)
            fold = need = w = 0.0
            for k, d in rv["bb_facing"].items():
                wk = fq.get(k, 0); w += wk; fold += wk * d["freq"].get("fold", 0); need += wk * d["amount"] / (d["amount"] + n["pot"])
            rows.append({"flop": flop, "board": b4 + rc, "kind": kind, "ftex": ftex, "bet": bet, "bigshare": big / bet if bet > 0.02 else None, "pot": n["pot"], "stack": t["stack"], "spr": t["stack"] / n["pot"],
                         "g": {k: {"share": v[0] / tot, "bet": v[1] / v[0], "big": (v[2] / v[1] if v[1] > 0.02 * v[0] else None)} for k, v in g.items() if v[0] > 0.3},
                         "air": {k: {"c": v[0], "bet": v[1] / v[0], "big": (v[2] / v[1] if v[1] > 0.02 * v[0] else None)} for k, v in air.items() if v[0] > 0.3},
                         "bluffshare": airb / allb if allb > 0.02 * tot else None, "bys": bys, "fold": fold / w if w > 0 else None, "need": need / w if w > 0 else None})
json.dump(rows, open(sys.argv[1] + "/../rows.json", "w"))
def m(xs):
    xs = [x for x in xs if x is not None]
    if not xs: return "   -          "
    xs2 = sorted(xs); return f"{100*st.mean(xs):5.1f}% ({100*xs2[int(.1*len(xs2))]:3.0f}-{100*xs2[min(len(xs2)-1,int(.9*len(xs2)))]:3.0f}, n={len(xs):3d})"
print("decisions", len(rows), "flops", len({r['flop'] for r in rows}))
print("\n== all: bet", m([r['bet'] for r in rows]), "| big share of bets", m([r['bigshare'] for r in rows]), "| BB folds", m([r['fold'] for r in rows]), "needs", m([r['need'] for r in rows]))
print("\n== share of bets that are hands with nothing", m([r['bluffshare'] for r in rows]), "| within half-pot bets", m([r['bys']['bet0.5'][0] for r in rows]), "| within pot bets", m([r['bys']['bet1'][0] for r in rows]))
print("   under a third to win: within half-pot bets", m([r['bys']['bet0.5'][1] for r in rows]), "| within pot bets", m([r['bys']['bet1'][1] for r in rows]))
print("\n== by strength group: share of range | bets | big size share of its bets")
for k in ["nothing", "weak", "middling", "strong", "best"]:
    print(f"  {k:9s}", m([r['g'][k]['share'] for r in rows if k in r['g']]), "|", m([r['g'][k]['bet'] for r in rows if k in r['g']]), "|", m([r['g'][k]['big'] for r in rows if k in r['g']]))
print("\n== hands with nothing, by kind: bets | big share")
for k in ["ace high", "king or queen high", "jack high or lower", "a pair that cannot win", "missed a straight draw", "never had a straight draw", "suited", "offsuit"]:
    print(f"  {k:26s}", m([r['air'][k]['bet'] for r in rows if k in r['air']]), "|", m([r['air'][k]['big'] for r in rows if k in r['air']]))
def split(name, key):
    print(f"\n== by {name}: n | all bet | nothing bets | strong+best bet | big share | BB folds")
    ks = collections.Counter(key(r) for r in rows)
    for k, n in ks.most_common():
        rs = [r for r in rows if key(r) == k]
        sb = [ (r['g'].get('strong',{}).get('bet')) for r in rs]
        print(f"  {str(k):34s} {n:4d} |", m([r['bet'] for r in rs]), "|", m([r['g']['nothing']['bet'] for r in rs if 'nothing' in r['g']]), "|", m(sb), "|", m([r['bigshare'] for r in rs]), "|", m([r['fold'] for r in rs]), "| bluffs of bets", m([r['bluffshare'] for r in rs]))
split("river card", lambda r: r['kind'])
split("flop high card", lambda r: r['ftex']['high'])
split("flop paired", lambda r: r['ftex']['paired'])
split("flop suits", lambda r: r['ftex']['suits'])
split("share of nothing in range", lambda r: "nothing under 25% of range" if r['g'].get('nothing',{}).get('share',0) < .25 else "25 to 40%" if r['g']['nothing']['share'] < .4 else "over 40%")
split("stack to pot", lambda r: "under 2" if r['spr'] < 2 else "2 to 3" if r['spr'] < 3 else "over 3")
