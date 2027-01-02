# Reads the folder harvest_spots.py writes and prints, for every spot of the map, how much was harvested and the
# plain figures of the decision: how often the spot is reached, and how the range splits between its actions.
# This is the coverage table; the rules themselves are written from the same folder by later scripts.
# usage: read_harvest.py <folder of .json.gz> [out.json]
import json, gzip, glob, sys, collections, statistics as st
DEC = ["oop_first", "ip_checked_to", "ip_facing_bet", "oop_facing_bet", "facing_raise", "facing_reraise"]; ENDS = ["checked_through", "oop_bet_called", "ip_bet_called", "raise_called"]
spots = collections.defaultdict(list)   # key -> [(flop, node, reach to the street, reach within it)]
ends = collections.defaultdict(list); nflops = 0
for f in sorted(glob.glob(sys.argv[1] + "/*.json.gz")):
    r = json.load(gzip.open(f))
    if r.get("error"): print("error in", r["flop"], r["error"]); continue
    nflops += 1
    for d, ns in r["spots"].items():
        for n in ns: spots[("flop", (), d)].append((r["flop"], n, 1.0))
    for e in ENDS: ends[("flop", ())].append((e, r["ends"].get(e, 0.0)))
    for t in r["turns"]:
        for d, ns in t["spots"].items():
            for n in ns: spots[("turn", (t["flop_end"],), d)].append((r["flop"], n, t["flop_reach"]))
        for rv in t["rivers"]:
            if "error" in rv: continue
            for d, ns in rv["spots"].items():
                for n in ns: spots[("river", (t["flop_end"], rv["turn_end"]), d)].append((r["flop"], n, t["flop_reach"] * rv["turn_reach"]))
# an all-in is a bet when nothing is faced and a raise when something is
def kind(name, facing): return "fold" if name == "fold" else "call" if name == "call" else "check" if name == "check" else "raise" if name.startswith("raise") or (name == "allin" and facing) else "bet"
rows = []
for street, n_before in (("flop", 0), ("turn", 1), ("river", 2)):
    import itertools
    for before in itertools.product(ENDS, repeat=n_before):
        for d in DEC:
            xs = spots.get((street, before, d), [])
            row = {"street": street, "before": list(before), "decision": d, "nodes": len(xs), "flops": len({x[0] for x in xs})}
            if xs:
                row["reach"] = round(st.mean(x[2] * x[1]["reach"] for x in xs), 4)
                mix = collections.defaultdict(list)
                for _, n, _ in xs:
                    m = collections.defaultdict(float)
                    for a, v in n["freq"].items(): m[kind(a, n["to_call"] > 0)] += v
                    for k in ("check", "bet", "fold", "call", "raise"): mix[k].append(m.get(k, 0.0))
                row["mix"] = {k: round(100 * st.mean(v), 1) for k, v in mix.items() if st.mean(v) > 0.0005}
            rows.append(row)
have = [r for r in rows if r["flops"] >= 10]; thin = [r for r in rows if 0 < r["flops"] < 10]; none = [r for r in rows if not r["flops"]]
print(f"{nflops} flops read. Of {len(rows)} spots: {len(have)} with 10 flops or more, {len(thin)} with fewer, {len(none)} never reached.")
for street in ("flop", "turn", "river"):
    rs = [r for r in rows if r["street"] == street]; print(f"\n== {street}: {sum(1 for r in rs if r['flops'] >= 10)} of {len(rs)} with 10 flops or more")
    for r in rs:
        if r["flops"]: print(f"  {'>'.join(r['before']) or '-':34s} {r['decision']:15s} flops {r['flops']:2d} nodes {r['nodes']:4d} reach {100*r['reach']:6.2f}%  {r['mix']}")
        elif street != "river": print(f"  {'>'.join(r['before']) or '-':34s} {r['decision']:15s} never reached")
if len(sys.argv) > 2: json.dump(rows, open(sys.argv[2], "w"))
