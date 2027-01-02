# The harvester for the spot map: for every flop of a library pack it reads every base spot of a heads-up hand after
# the flop, in balanced play. The flop is read from the pack as it stands. Each way the flop can end is followed onto
# a few turn cards, which the pack solves on demand from the ranges its flop strategy leaves; each way a turn can end
# is followed onto a few river cards. Nothing is solved against a habit here.
#
# A street is read the same way everywhere (read_street): the six decisions of the map, and the four ways the street
# can end with both players in. Where a line asks for a bet or a raise, the size used most is followed (and the second
# size too, for a bet that is faced). A line that comes up less than MIN of the time is not followed: its strategy
# would be noise. How often each line is reached is kept, so a spot that hardly happens can say so.
#
# usage: harvest_spots.py <part> <parts> <folder of .plib> <out folder> <scratch folder> [turn cards] [river cards]
# writes <out>/<flop>.json.gz
import pontiac, json, gzip, sys, os, random, time, glob
part, parts, LIB, OUT, TMP = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
TURNS = int(sys.argv[6]) if len(sys.argv) > 6 else 3; RIVERS = int(sys.argv[7]) if len(sys.argv) > 7 else 3
MIN = 0.02        # an action taken less often than this is not followed
MIN_REACH = 0.01  # a way for a street to end that comes up less often than this is not carried to the next street
AGGR = lambda a: a["name"].startswith(("bet", "raise")) or a["name"] == "allin"
def act(n, name): return next((a for a in n["actions"] if a["name"] == name), None)
def slim(n, reach, seat, committed, faced=None):
    me = n["player"]; top = max(committed.values(), default=0.0); to_call = round(top - committed.get(me, 0.0), 4)
    d = {"seat": seat, "pot": n["pot_bb"], "reach": round(reach, 5), "to_call": to_call, "combos": n.get("range_combos"),
         "freq": {a["name"]: round(a["frequency"], 4) for a in n["actions"]}, "amount": {a["name"]: a["amount_bb"] for a in n["actions"]},
         "cls": {h: [round(v["combos"], 3), round(v.get("equity", 0), 4), round(v.get("ev_bb", 0), 3), {k: round(x, 3) for k, x in v["freqs"].items()}, {k: round(x, 3) for k, x in v.get("action_ev_bb", {}).items()}] for h, v in n["by_class"].items() if v["combos"] > 0.005}}
    if faced: d["faced"] = faced
    return d
def read_street(q, root, last):
    """The six decisions of one street and the ways it ends. q(path) reads a node; root is the street's first node."""
    spots = {k: [] for k in ("oop_first", "ip_checked_to", "ip_facing_bet", "oop_facing_bet", "facing_raise", "facing_reraise")}; ends = {}
    n0 = q(root); oop = n0["player"]; spots["oop_first"].append(slim(n0, 1.0, "oop", {}))
    def after_bet(bet, reach, bettor_seat, bettor, caller_seat, spot, end):
        """bet: the action just taken by `bettor`. Reads the caller facing it, then a raise and a re-raise if they are used."""
        n = q(bet["path"]); com = {bettor: bet["amount_bb"], n["player"]: 0.0}
        spots[spot].append(slim(n, reach, caller_seat, com, {"kind": "bet", "name": bet["name"], "amount": bet["amount_bb"], "of_pot": round(bet["amount_bb"] / (n["pot_bb"] - bet["amount_bb"]), 3)}))
        call = act(n, "call")
        if call and not last and (end not in ends or reach * call["frequency"] > ends[end][1]): ends[end] = (call["path"], reach * call["frequency"])
        rs = sorted([a for a in n["actions"] if AGGR(a)], key=lambda a: -a["frequency"])
        if not rs or rs[0]["frequency"] < MIN: return
        r = rs[0]; n3 = q(r["path"]); com3 = {n["player"]: r["amount_bb"], bettor: bet["amount_bb"]}; reach3 = reach * r["frequency"]
        spots["facing_raise"].append(slim(n3, reach3, bettor_seat, com3, {"kind": "raise", "name": r["name"], "amount": r["amount_bb"], "over": bet["amount_bb"]}))
        call3 = act(n3, "call")
        if call3 and not last and ("raise_called" not in ends or reach3 * call3["frequency"] > ends["raise_called"][1]): ends["raise_called"] = (call3["path"], reach3 * call3["frequency"])
        rr = sorted([a for a in n3["actions"] if AGGR(a)], key=lambda a: -a["frequency"])
        if rr and rr[0]["frequency"] >= MIN:
            x = rr[0]; n4 = q(x["path"]); com4 = {bettor: x["amount_bb"], n["player"]: r["amount_bb"]}
            spots["facing_reraise"].append(slim(n4, reach3 * x["frequency"], caller_seat, com4, {"kind": "reraise", "name": x["name"], "amount": x["amount_bb"], "over": r["amount_bb"]}))
    chk = act(n0, "check")
    if chk and chk["frequency"] >= MIN:
        n1 = q(chk["path"]); spots["ip_checked_to"].append(slim(n1, chk["frequency"], "ip", {}))
        c2 = act(n1, "check")
        if c2 and not last: ends["checked_through"] = (c2["path"], chk["frequency"] * c2["frequency"])
        for i, b in enumerate(sorted([a for a in n1["actions"] if AGGR(a)], key=lambda a: -a["frequency"])[:2]):
            if b["frequency"] >= MIN: after_bet(b, chk["frequency"] * b["frequency"], "ip", n1["player"], "oop", "oop_facing_bet", "ip_bet_called")
    for b in sorted([a for a in n0["actions"] if AGGR(a)], key=lambda a: -a["frequency"])[:2]:
        if b["frequency"] >= MIN: after_bet(b, b["frequency"], "oop", oop, "ip", "ip_facing_bet", "oop_bet_called")
    return spots, ends
for fi, lib in enumerate(sorted(glob.glob(LIB + "/*.plib"))):
    if fi % parts != part: continue
    name = os.path.basename(lib)[:-5]; dest = f"{OUT}/{name}.json.gz"
    if os.path.exists(dest): continue
    t0 = time.time(); r = random.Random(name); nq = [0]
    def ql(path): nq[0] += 1; return pontiac.query(lib, path)
    rec = {"flop": name, "turns": [], "skipped": []}
    try:
        info = pontiac.info(lib); rec["board"] = info["board"]; rec["stack"] = info["spot"]["effective_stack_bb"]; rec["pot"] = info["spot"]["pot_bb"]
        rec["spots"], fends = read_street(ql, "flop", False); rec["ends"] = {k: round(v[1], 5) for k, v in fends.items()}
        for fe, (fpath, freach) in fends.items():
            if freach < MIN_REACH: rec["skipped"].append(["flop", fe, round(freach, 5)]); continue
            deal = ql(fpath)
            for tc in r.sample(sorted(deal["cards"].keys()), TURNS):
                tf = f"{TMP}/t_{part}.pontiac"; t = pontiac.query(lib, f"{fpath}/turn={tc}", save_turn=tf); nq[0] += 1
                def qt(path): nq[0] += 1; return pontiac.query(tf, path)
                tr = {"flop_end": fe, "flop_reach": round(freach, 5), "turn": tc, "board": t["board"], "pot": t["pot_bb"], "expl": (t.get("turn_solve") or {}).get("exploitability_pct"), "rivers": []}
                tr["spots"], tends = read_street(qt, "turn", False); tr["ends"] = {k: round(v[1], 5) for k, v in tends.items()}
                used = {t["board"][i:i + 2] for i in range(0, 8, 2)}; deck = [x + s for x in "23456789TJQKA" for s in "cdhs" if x + s not in used]
                for te, (tpath, treach) in tends.items():
                    if treach < MIN_REACH: rec["skipped"].append(["turn", fe, tc, te, round(treach, 5)]); continue
                    for rc in r.sample(deck, RIVERS):
                        try:
                            sp, _ = read_street(qt, f"{tpath}/river={rc}", True); tr["rivers"].append({"turn_end": te, "turn_reach": round(treach, 5), "river": rc, "spots": sp})
                        except Exception as e: tr["rivers"].append({"turn_end": te, "river": rc, "error": str(e)[:160]})
                rec["turns"].append(tr)
    except Exception as e: rec["error"] = str(e)[:300]
    rec["seconds"] = round(time.time() - t0, 1); rec["queries"] = nq[0]
    with gzip.open(dest, "wt") as f: json.dump(rec, f, separators=(",", ":"))
    print(name, rec["seconds"], nq[0], len(rec["turns"]), rec.get("error", ""), flush=True)
