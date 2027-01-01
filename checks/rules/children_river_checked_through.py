# The solves behind the narrower rules under "in position on the river after the turn checks through":
# for each library flop the flop goes check, bet, call; three turn cards; each turn solved in balance from the ranges
# the stored flop strategy leaves; then every river decision after check, check is read on eight river cards,
# by kind of hand, with what each size is worth. No habit solves: this is the balanced side only.
import pontiac, json, sys, os, random, time, glob
LIB, OUT, TMP = sys.argv[3], sys.argv[4], sys.argv[5]
part, parts = int(sys.argv[1]), int(sys.argv[2]); RIVERS = 8
def acts(n): return {a["name"]: a for a in n["actions"]}
def slim(n):
    return {"pot": n["pot_bb"], "combos": n.get("range_combos"),
            "freq": {a["name"]: round(a["frequency"], 4) for a in n["actions"]}, "amount": {a["name"]: a["amount_bb"] for a in n["actions"]},
            "cls": {h: [round(v["combos"], 3), round(v.get("equity", 0), 4), round(v.get("ev_bb", 0), 4), {k: round(x, 4) for k, x in v["freqs"].items()}, {k: round(x, 4) for k, x in v.get("action_ev_bb", {}).items()}] for h, v in n["by_class"].items() if v["combos"] > 0.001}}
def rng(n): return ",".join(f"{h}:{v['weight']:.3f}" for h, v in n["by_combo"].items() if v["weight"] > 0.002)
for fi, lib in enumerate(sorted(glob.glob(LIB + "/*.plib"))):
    if fi % parts != part: continue
    name = os.path.basename(lib)[:-5]; dest = f"{OUT}/{name}.json"
    if os.path.exists(dest): continue
    t0 = time.time(); rec = {"flop": name, "turns": []}
    try:
        spot0 = pontiac.info(lib)["spot"]
        chk = acts(pontiac.query(lib, "flop"))["check"]
        sbn = pontiac.query(lib, chk["path"]); bet = max([a for a in sbn["actions"] if a["name"].startswith("bet")], key=lambda a: a["frequency"])
        call = acts(pontiac.query(lib, bet["path"]))["call"]
        deal = pontiac.query(lib, call["path"]); r = random.Random(name); turns = r.sample(sorted(deal["cards"].keys()), 3)
        for tc in turns:
            tf = f"{TMP}/t_{part}.pontiac"; t = pontiac.query(lib, f"{call['path']}/turn={tc}", save_turn=tf)
            pot = t["pot_bb"]; stack = spot0["effective_stack_bb"] - (pot - spot0["pot_bb"]) / 2; board = t["board"]
            a = pontiac.query(tf, "turn", detail="combo"); b = pontiac.query(tf, "turn/BB_check", detail="combo")
            spot = {"players": ["SB", "BB"], "effective_stack_bb": round(stack, 3), "pot_bb": pot, "board": board, "ranges": {"BB": rng(a), "SB": rng(b)},
                    "bet_tree": {"allin_threshold": 0.67, "turn": spot0["bet_tree"]["turn"], "river": spot0["bet_tree"]["river"]}, "rake": 0,
                    "target_exploitability_pct": 0.15, "detail": "class", "threads": 1, "max_seconds": 120}
            nf = f"{TMP}/n_{part}.pontiac"; res = pontiac.solve(spot, save=nf)
            tr = {"turn": tc, "board": board, "pot": pot, "stack": round(stack, 3), "expl": res["exploitability_pct"], "flop_bet": bet["name"], "rivers": []}
            base = acts(pontiac.query(nf, "turn/BB_check"))["check"]["path"]
            used = set(board[i:i+2] for i in range(0, 8, 2)); deck = [x + s for x in "23456789TJQKA" for s in "cdhs" if x + s not in used]
            for rc in r.sample(deck, RIVERS):
                rv = {"river": rc}
                try:
                    r0 = pontiac.query(nf, f"{base}/river={rc}")
                    if r0["kind"] != "decision": raise RuntimeError("no river decision")
                    sbr = pontiac.query(nf, acts(r0)["check"]["path"]); rv["bb_check"] = acts(r0)["check"]["frequency"]; rv["sb"] = slim(sbr); rv["bb_facing"] = {}
                    for x in sbr["actions"]:
                        if x["name"].startswith("bet") or x["name"] == "allin":
                            f = pontiac.query(nf, x["path"]); rv["bb_facing"][x["name"]] = {"freq": {y["name"]: round(y["frequency"], 4) for y in f["actions"]}, "amount": x["amount_bb"]}
                except Exception as e: rv["error"] = str(e)[:200]
                tr["rivers"].append(rv)
            rec["turns"].append(tr)
    except Exception as e: rec["error"] = str(e)[:300]
    rec["seconds"] = round(time.time() - t0, 1)
    json.dump(rec, open(dest, "w")); print(name, rec["seconds"], rec.get("error", ""), flush=True)
