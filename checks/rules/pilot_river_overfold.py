# Pilot for the rule library: the same turn spots solved balanced and against a big blind who folds rivers too often.
# For each library flop: flop goes check, bet, call; three turn cards; each turn is solved from the ranges the stored flop
# strategy leaves, then again with the habit at full and half strength. River decisions are read on three river cards.
import pontiac, json, sys, os, random, time, glob
LIB = "/home/claude/libwt/out/hu20a_raise"; OUT = "/tmp/rules/out"
part, parts = int(sys.argv[1]), int(sys.argv[2])
STRENGTH = 0.25
def acts(n): return {a["name"]: a for a in n["actions"]}
def slim(n):
    # per hand class: combos, equity, value, and what each action is worth
    return {"player": n["player"], "pot": n["pot_bb"], "line": n.get("line_frequency"), "combos": n.get("range_combos"),
            "freq": {a["name"]: round(a["frequency"], 4) for a in n["actions"]}, "amount": {a["name"]: a["amount_bb"] for a in n["actions"]},
            "cls": {h: [round(v["combos"], 3), round(v.get("equity", 0), 4), round(v.get("ev_bb", 0), 4), {k: round(x, 4) for k, x in v["freqs"].items()}, {k: round(x, 4) for k, x in v.get("action_ev_bb", {}).items()}] for h, v in n["by_class"].items() if v["combos"] > 0.001}}
def rng(n): return ",".join(f"{h}:{v['weight']:.3f}" for h, v in n["by_combo"].items() if v["weight"] > 0.002)
flops = sorted(glob.glob(LIB + "/*.plib"))
for fi, lib in enumerate(flops):
    if fi % parts != part: continue
    name = os.path.basename(lib)[:-5]; dest = f"{OUT}/{name}.json"
    if os.path.exists(dest): continue
    t0 = time.time(); rec = {"flop": name, "turns": []}
    try:
        info = pontiac.info(lib); spot0 = info["spot"]
        root = pontiac.query(lib, "flop"); chk = acts(root)["check"]
        sbn = pontiac.query(lib, chk["path"]); bets = [a for a in sbn["actions"] if a["name"].startswith("bet")]
        bet = max(bets, key=lambda a: a["frequency"])
        bbn = pontiac.query(lib, bet["path"]); call = acts(bbn)["call"]
        rec["flop_line"] = {"bb_check": chk["frequency"], "sb_bet": bet["name"], "sb_bet_freq": bet["frequency"], "sb_mix": {a["name"]: a["frequency"] for a in sbn["actions"]}, "bb_call": call["frequency"], "bb_mix": {a["name"]: a["frequency"] for a in bbn["actions"]}}
        deal = pontiac.query(lib, call["path"]); cards = sorted(deal["cards"].keys())
        r = random.Random(name); turns = r.sample(cards, 3)
        for tc in turns:
            tf = f"/tmp/rules/tmp_{part}.pontiac"
            t = pontiac.query(lib, f"{call['path']}/turn={tc}", save_turn=tf)
            pot = t["pot_bb"]; stack = spot0["effective_stack_bb"] - (pot - spot0["pot_bb"]) / 2
            a = pontiac.query(tf, "turn", detail="combo"); b = pontiac.query(tf, "turn/BB_check", detail="combo")
            board = t["board"]
            spot = {"players": ["SB", "BB"], "effective_stack_bb": round(stack, 3), "pot_bb": pot, "board": board, "ranges": {"BB": rng(a), "SB": rng(b)},
                    "bet_tree": {"allin_threshold": 0.67, "turn": spot0["bet_tree"]["turn"], "river": spot0["bet_tree"]["river"]}, "rake": 0,
                    "target_exploitability_pct": 0.15, "detail": "class", "threads": 1, "max_seconds": 120}
            tr = {"turn": tc, "board": board, "pot": pot, "stack": round(stack, 3), "weight_ev": deal["cards"][tc]}
            for label, s in (("full", STRENGTH), ("half", STRENGTH / 2)):
                sp = dict(spot); sp["habits"] = [{"player": "BB", "effect": "fold_more", "strength": s, "street": "river"}]
                hf = f"/tmp/rules/h_{part}.pontiac"
                res = pontiac.solve(sp, save=hf if label == "full" else None)
                tr[label] = {"ev": res["ev_bb"], "expl": res["exploitability_pct"], "open": res["exploitability_ignoring_locks_pct"], "locked": res["locked_decisions"],
                             "turn_sb": slim(res["nodes"]["turn/BB_check"]), "turn_bb": slim(res["nodes"]["turn"])}
                if label == "full":
                    tr["normal"] = {"ev": res["normal"]["ev_bb"], "expl": res["normal"]["exploitability_pct"], "turn_sb": slim(res["normal"]["nodes"]["turn/BB_check"]), "turn_bb": slim(res["normal"]["nodes"]["turn"])}
            # river decisions, read from the saved pair of solves
            nsb = res_nodes = None
            nf = f"/tmp/rules/n_{part}.pontiac"; pontiac.solve(spot, save=nf)
            sbt = pontiac.query(nf, "turn/BB_check"); ta = acts(sbt)
            tbet = max([x for x in sbt["actions"] if x["name"].startswith("bet")], key=lambda x: x["frequency"])
            used = set(board[i:i+2] for i in range(0, 8, 2)); deck = [r_ + s_ for r_ in "23456789TJQKA" for s_ in "cdhs" if r_ + s_ not in used]
            rcs = r.sample(deck, 3); tr["rivers"] = []
            for k, rc in enumerate(rcs):
                kind = "check_check" if k < 2 else "bet_call"
                base = ta["check"]["path"] if k < 2 else acts(pontiac.query(nf, tbet["path"]))["call"]["path"]
                rv = {"river": rc, "after": kind, "turn_bet": tbet["name"]}
                try:
                    for which, sf in (("normal", nf), ("full", hf)):
                        r0 = pontiac.query(sf, f"{base}/river={rc}")
                        if r0["kind"] != "decision": raise RuntimeError("no river decision")
                        sbr = pontiac.query(sf, acts(r0)["check"]["path"])
                        d = {"bb_first": slim(r0), "sb": slim(sbr), "bb_facing": {}}
                        for x in sbr["actions"]:
                            if x["name"].startswith("bet") or x["name"] == "allin":
                                f = pontiac.query(sf, x["path"]); d["bb_facing"][x["name"]] = {"freq": {y["name"]: round(y["frequency"], 4) for y in f["actions"]}, "amount": x["amount_bb"], "pot": sbr["pot_bb"]}
                        rv[which] = d
                except Exception as e: rv["error"] = str(e)[:200]
                tr["rivers"].append(rv)
            rec["turns"].append(tr)
    except Exception as e:
        rec["error"] = str(e)[:300]
    rec["seconds"] = round(time.time() - t0, 1)
    json.dump(rec, open(dest, "w")); print(name, rec["seconds"], rec.get("error", ""), flush=True)
