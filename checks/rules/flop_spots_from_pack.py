# Reads two flop spots straight from a library pack, with no solving: in position after a check (which hands bet,
# what size), and out of position facing that bet (fold, call or raise). One decision per flop; prints the figures
# and the splits by kind of flop, to see whether a base rule and its narrower rules can be read off a pack as it stands.
# usage: flop_spots_from_pack.py <folder of .plib>
import pontiac, glob, sys, os, statistics as st, collections, time
R = "23456789TJQKA"; t0 = time.time(); rows = []
def grp(eq): return 'weak' if eq < 1/3 else 'middling' if eq < 0.5 else 'good' if eq < 2/3 else 'strong'
for lib in sorted(glob.glob(sys.argv[1] + "/*.plib")):
    name = os.path.basename(lib)[:-5]; fr = sorted([R.index(name[i]) for i in (0, 2, 4)], reverse=True); fs = [name[i] for i in (1, 3, 5)]
    root = pontiac.query(lib, "flop"); chk = [a for a in root["actions"] if a["name"] == "check"][0]
    n = pontiac.query(lib, chk["path"]); fq = {a["name"]: a["frequency"] for a in n["actions"]}; bet = 1 - fq.get("check", 0)
    g = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
    for h, v in n["by_class"].items():
        c = v["combos"]; b = sum(x for k, x in v["freqs"].items() if k != "check"); big = sum(x for k, x in v["freqs"].items() if k not in ("check", "bet0.33"))
        x = g[grp(v.get("equity", 0))]; x[0] += c; x[1] += c * b; x[2] += c * big
    face = {}
    for a in n["actions"]:
        if a["name"] == "check" or a["frequency"] < 0.02: continue
        f = pontiac.query(lib, a["path"]); ff = {y["name"]: y["frequency"] for y in f["actions"]}
        face[a["name"]] = {"w": a["frequency"], "fold": ff.get("fold", 0), "call": ff.get("call", 0), "raise": 1 - ff.get("fold", 0) - ff.get("call", 0), "need": a["amount_bb"] / (a["amount_bb"] + n["pot_bb"])}
    gap = fr[0] - fr[2]
    rows.append({"flop": name, "bb_check": chk["frequency"], "bet": bet, "small": fq.get("bet0.33", 0) / bet if bet > 0.02 else None, "eq": n.get("range_equity"),
                 "g": {k: {"bet": v[1] / v[0], "big": v[2] / v[1] if v[1] > 0.02 * v[0] else None} for k, v in g.items() if v[0] > 0.3}, "face": face,
                 "high": "ace high" if fr[0] == 12 else "king or queen high" if fr[0] >= 10 else "jack high or lower", "paired": len(set(fr)) < 3, "suits": {1: "one suit", 2: "two of a suit", 3: "three suits"}[len(set(fs))],
                 "joined": "paired" if len(set(fr)) < 3 else "close together (within 4)" if gap <= 4 else "spread out"})
def m(xs):
    xs = [x for x in xs if x is not None]
    if not xs: return "  -  "
    s = sorted(xs); return f"{100*st.mean(xs):5.1f}% ({100*s[int(.1*len(s))]:3.0f}-{100*s[min(len(s)-1,int(.9*len(s)))]:3.0f}, n={len(xs):2d})"
def facing(rs, key): 
    out = []
    for r in rs:
        w = sum(f["w"] for f in r["face"].values())
        out.append(sum(f["w"] * f[key] for f in r["face"].values()) / w if w > 0 else None)
    return out
print(f"{len(rows)} flops read in {time.time()-t0:.0f} s, no solving")
print("out of position checks first:", m([r['bb_check'] for r in rows]))
print("IN POSITION AFTER A CHECK: bets", m([r['bet'] for r in rows]), "| small size share of bets", m([r['small'] for r in rows]), "| flops where over 90% of hands bet:", sum(1 for r in rows if r['bet'] > .9), "| under 60%:", sum(1 for r in rows if r['bet'] < .6))
for k in ["weak", "middling", "good", "strong"]: print(f"   {k:9s} bets", m([r['g'][k]['bet'] for r in rows if k in r['g']]), "| big size share", m([r['g'][k]['big'] for r in rows if k in r['g']]))
print("FACING THAT BET: fold", m(facing(rows, 'fold')), "| call", m(facing(rows, 'call')), "| raise", m(facing(rows, 'raise')), "| a bluff needs", m(facing(rows, 'need')))
for size in ("bet0.33", "bet0.75"):
    rs = [r for r in rows if size in r['face']]; print(f"   facing {size}: fold", m([r['face'][size]['fold'] for r in rs]), "| raise", m([r['face'][size]['raise'] for r in rs]), "| needs", m([r['face'][size]['need'] for r in rs]))
for name, key in (("highest card", "high"), ("how joined", "joined"), ("suits", "suits")):
    print(f"\n== by {name}: flops | bets | small share | fold to it | raise it")
    for k, c in collections.Counter(r[key] for r in rows).most_common():
        rs = [r for r in rows if r[key] == k]; print(f"  {k:28s} {c:2d} |", m([r['bet'] for r in rs]), "|", m([r['small'] for r in rs]), "|", m(facing(rs, 'fold')), "|", m(facing(rs, 'raise')))
