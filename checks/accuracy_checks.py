"""Checks of the solver's answers that anyone can rerun, against answers known without it.

    python3 checks/accuracy_checks.py <path to the pontiac program> [--markdown]

1. A river game with a textbook answer (the bettor holds the best hand or nothing, the caller can only beat a
   bluff), at three bet sizes, on the two-player engine and on the three-player engine with one seat folded.
2. The two engines, which share no solving code, on the same ordinary river spot.
3. Prize money (ICM) against a count of every finishing order written out here.
4. The same spot solved twice gives the same answer.
5. A tighter target moves the answer less than the accuracy the looser solve reported.
Prints JSON ("ok": true when every check passed); --markdown prints the table for docs/ACCURACY.md.
"""
import itertools, json, os, subprocess, sys, tempfile

def solver(binary):
    def run(args):
        p = subprocess.run([binary] + args, capture_output=True, text=True, timeout=900)
        out = json.loads(p.stdout)
        if out.get("ok") is False: raise RuntimeError(out.get("error"))
        return out
    def solve(spot):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(spot, f)
        try: return run(["solve", f.name])
        finally: os.unlink(f.name)
    return run, solve

BOARD = "2c3d7h8s9c"   # no straight or flush is possible with the hands below: aces beat queens beat jacks
POT = 10.0

def polar(solve, size, three):
    """The bettor holds AA (always best) or JJ (always worst) in equal numbers; the caller holds QQ. One bet size, no
    raises. The answer: bet every AA, bluff JJ size/(1+size) of the time, call 1/(1+size) of the time; the caller is
    worth pot/2 x 1/(1+size)."""
    tree = {"river": {"bet": [size], "raise": []}}
    if three:
        spot = {"players": ["SB", "BB", "BTN"], "folded": ["SB"], "effective_stack_bb": 100, "pot_bb": POT, "board": BOARD,
                "ranges": {"SB": ANY, "BB": "QQ", "BTN": "AA,JJ"}, "bet_tree": {**tree, "max_raises": 0}}
        bettor = "BTN"
    else:
        spot = {"players": ["SB", "BB"], "effective_stack_bb": 100, "pot_bb": POT, "board": BOARD,
                "ranges": {"SB": "AA,JJ", "BB": "QQ"}, "bet_tree": tree}
        bettor = "SB"
    spot.update({"target_exploitability_pct": 0.02, "max_seconds": 60, "detail": "class"})
    r = solve(spot)
    bet = next(a["name"] for a in r["nodes"]["river/BB_check"]["actions"] if a["name"].startswith("bet"))
    after = r["nodes"]["river/BB_check"]["by_class"]
    facing = r["nodes"][f"river/BB_check/{bettor}_{bet}"]["by_class"]["QQ"]["freqs"]
    return {"size": size, "engine": "three-player" if three else "two-player",
            "value_bets": after["AA"]["freqs"][bet], "bluffs": after["JJ"]["freqs"][bet], "calls": facing["call"],
            "caller_ev": r["ev_bb"]["BB"], "bettor_ev": r["ev_bb"][bettor], "reported_pct": r["exploitability_pct"],
            "want_bluffs": size / (1 + size), "want_calls": 1 / (1 + size), "want_caller_ev": POT / 2 / (1 + size)}

RANGES = {"last": "QQ,88,33,AQs-A9s,KQs,QJs,QTs,AQo,KQo,QJo,A8s,98s,JTs,T9s,KhJh,Ah5h,Ah4h,76s,65s",
          "first": "Q9s,Q8s,Q7s,Q9o,KQo:0.5,A8s,K8s,98s,87s,A3s,JJ:0.25,TT,99,77,66,KhTh,Jh9h,A5s,A4s,64s,54s"}

R = "AKQJT98765432"
# every hand, for a player who folded and whose cards are unknown: then the two players left hold exactly what they
# would in a two-player spot
ANY = ",".join(["22+"] + [f"{R[i]}2{k}+" if i < 11 else f"32{k}" for k in "so" for i in range(12)])

def engines(solve):
    """An ordinary river spot (the ranges of examples/river_quick.json, two bet sizes, no raises) on both engines."""
    tree = {"river": {"bet": [0.5, 1.0], "raise": []}}
    common = {"effective_stack_bb": 100, "pot_bb": 12, "board": "Qh8c3h5d2s", "target_exploitability_pct": 0.05, "max_seconds": 120, "detail": "class"}
    two = solve({**common, "players": ["SB", "BB"], "ranges": {"SB": RANGES["last"], "BB": RANGES["first"]}, "bet_tree": tree})
    three = solve({**common, "players": ["SB", "BB", "BTN"], "folded": ["SB"], "ranges": {"SB": ANY, "BB": RANGES["first"], "BTN": RANGES["last"]}, "bet_tree": {**tree, "max_raises": 0}})
    def freqs(r, node): return {a["name"]: a["frequency"] for a in r["nodes"][node]["actions"]}
    rows = []
    for what, a, b in [("first player's value (bb)", two["ev_bb"]["BB"], three["ev_bb"]["BB"]), ("last player's value (bb)", two["ev_bb"]["SB"], three["ev_bb"]["BTN"])]:
        rows.append({"what": what, "two": a, "three": b, "gap": abs(a - b)})
    for node, who in [("river", "first player, to open"), ("river/BB_check", "last player, checked to")]:
        fa, fb = freqs(two, node), freqs(three, node)
        for name in fa: rows.append({"what": f"{who}: {name}", "two": fa[name], "three": fb.get(name, float("nan")), "gap": abs(fa[name] - fb.get(name, float("nan")))})
    return {"rows": rows, "two_pct": two["exploitability_pct"], "three_pct": three["exploitability_pct"], "pot": 12}

def icm_by_hand(stacks, payouts):
    """Every finishing order, each place won in proportion to the chips of those still to be placed."""
    n = len(stacks); out = [0.0] * n; total = float(sum(stacks))
    for order in itertools.permutations(range(n), min(len(payouts), n)):
        p, left = 1.0, total
        for i in order: p *= stacks[i] / left; left -= stacks[i]
        for place, i in enumerate(order): out[i] += p * payouts[place]
    return out

def icm(run):
    cases = [([5000, 3000, 2000], [50, 30, 20]), ([8000, 1500, 500], [50, 30, 20]), ([4000, 3000, 2000, 1000], [50, 30, 20]), ([6000, 2500, 900, 400, 200], [40, 30, 20, 10])]
    worst = 0.0; rows = []
    for stacks, pay in cases:
        got = run(["icm", "--stacks", ",".join(map(str, stacks)), "--payouts", ",".join(map(str, pay))])
        vals = got["prize_value"]
        want = icm_by_hand(stacks, pay); gap = max(abs(a - b) for a, b in zip(vals, want)); worst = max(worst, gap)
        rows.append({"stacks": stacks, "payouts": pay, "largest_gap": gap})
    return {"rows": rows, "worst": worst}

def same_twice(solve):
    spot = {"players": ["SB", "BB"], "effective_stack_bb": 14, "pot_bb": 12, "board": "Qh8c3h5d2s", "ranges": {"SB": RANGES["last"], "BB": RANGES["first"]},
            "bet_tree": {"river": {"bet": [0.5, 1.0], "raise": [2.5]}, "allin_threshold": 0.67}, "target_exploitability_pct": 0.2, "max_seconds": 60, "threads": 2}
    a, b = solve(spot), solve(spot)
    return {"same": a["nodes"] == b["nodes"] and a["ev_bb"] == b["ev_bb"], "iterations": a["iterations"]}

def tighter(solve):
    """The same spot at looser and tighter targets: how far the value moves, beside the accuracy each solve reported."""
    base = {"players": ["SB", "BB"], "effective_stack_bb": 40, "pot_bb": 12, "board": "Qh8c3h5d", "ranges": {"SB": RANGES["last"], "BB": RANGES["first"]},
            "bet_tree": {"turn": {"bet": [0.66], "raise": [3]}, "river": {"bet": [0.75], "raise": [3]}}, "max_seconds": 300, "detail": "class"}
    out = []
    for target in [1.0, 0.25, 0.02]:
        r = solve({**base, "target_exploitability_pct": target}); out.append({"target": target, "reported_pct": r["exploitability_pct"], "ev": r["ev_bb"]["SB"], "seconds": r["total_seconds"]})
    for row in out: row["moved_pct_of_pot"] = abs(row["ev"] - out[-1]["ev"]) / 12 * 100
    return out

def run_all(binary):
    run, solve = solver(binary)
    res = {"version": run(["info", "x"])["version"] if False else subprocess.run([binary, "version"], capture_output=True, text=True).stdout.strip()}
    res["polar"] = [polar(solve, s, three) for s in (0.5, 1.0, 2.0) for three in (False, True)]
    res["engines"] = engines(solve); res["icm"] = icm(run); res["twice"] = same_twice(solve); res["tighter"] = tighter(solve)
    bad = []
    for p in res["polar"]:
        tol = 0.005
        for got, want, what in [(p["value_bets"], 1, "value bets"), (p["bluffs"], p["want_bluffs"], "bluffs"), (p["calls"], p["want_calls"], "calls")]:
            if abs(got - want) > tol: bad.append(f"textbook river, {p['engine']}, bet {p['size']}: {what} {got} against {want}")
        if abs(p["caller_ev"] - p["want_caller_ev"]) > tol * POT: bad.append(f"textbook river, {p['engine']}, bet {p['size']}: caller's value {p['caller_ev']} against {p['want_caller_ev']}")
    e = res["engines"]; allowed = (e["two_pct"] + e["three_pct"]) / 100 * e["pot"]
    for r in e["rows"]:
        if "value" in r["what"] and r["gap"] > max(allowed, 0.01): bad.append(f"two engines: {r['what']} {r['two']} against {r['three']}")
        if "value" not in r["what"] and r["gap"] > 0.05: bad.append(f"two engines: {r['what']} {r['two']} against {r['three']}")
    if res["icm"]["worst"] > 1e-3: bad.append(f"prize money: largest gap {res['icm']['worst']}")  # the program prints four decimals
    if not res["twice"]["same"]: bad.append("the same spot solved twice gave two answers")
    for row in res["tighter"]:
        if row["reported_pct"] > row["target"] + 1e-9: bad.append(f"target {row['target']}: reported {row['reported_pct']}")
        if row["moved_pct_of_pot"] > row["reported_pct"] + 0.02: bad.append(f"target {row['target']}: the value moved {row['moved_pct_of_pot']:.3f}% of the pot, more than the {row['reported_pct']}% reported")
    res["ok"] = not bad; res["problems"] = bad
    return res

def markdown(res):
    pc = lambda x: f"{x * 100:.1f}%"
    L = [f"Program: `{res['version']}`", "", "**1. A river game with a textbook answer**", "",
         "| Bet (share of pot) | Engine | Value hands bet | Bluffs: solver | Bluffs: textbook | Calls: solver | Calls: textbook | Caller's value: solver | textbook |", "|---|---|---|---|---|---|---|---|---|"]
    for p in res["polar"]: L.append(f"| {p['size']} | {p['engine']} | {pc(p['value_bets'])} | {pc(p['bluffs'])} | {pc(p['want_bluffs'])} | {pc(p['calls'])} | {pc(p['want_calls'])} | {p['caller_ev']:.3f} bb | {p['want_caller_ev']:.3f} bb |")
    e = res["engines"]
    L += ["", f"**2. Two engines, one ordinary river spot** (each solved to within {e['two_pct']}% and {e['three_pct']}% of the pot)", "", "| | Two-player engine | Three-player engine, one seat folded | Gap |", "|---|---|---|---|"]
    for r in e["rows"]:
        v = "value" in r["what"]; L.append(f"| {r['what']} | {r['two']:.3f} | {r['three']:.3f} | {r['gap']:.3f} |" if v else f"| {r['what']} | {pc(r['two'])} | {pc(r['three'])} | {r['gap'] * 100:.1f} points |")
    L += ["", "**3. Prize money (ICM) against every finishing order counted out**", "", "| Stacks | Payouts | Largest gap |", "|---|---|---|"]
    for r in res["icm"]["rows"]: L.append(f"| {', '.join(map(str, r['stacks']))} | {', '.join(map(str, r['payouts']))} | {r['largest_gap']:.6f} |")
    L += ["", f"**4. The same spot solved twice:** {'the same answer, to the last digit' if res['twice']['same'] else 'two different answers'}.", "",
          "**5. A tighter target**", "", "| Target (% of pot) | Reported accuracy | Last player's value | Moved, against the tightest solve |", "|---|---|---|---|"]
    for r in res["tighter"]: L.append(f"| {r['target']} | {r['reported_pct']}% | {r['ev']:.4f} bb | {r['moved_pct_of_pot']:.3f}% of the pot |")
    L += ["", "All checks passed." if res["ok"] else "**Problems:** " + "; ".join(res["problems"])]
    return "\n".join(L)

if __name__ == "__main__":
    res = run_all(sys.argv[1])
    print(markdown(res) if "--markdown" in sys.argv else json.dumps(res, indent=1))
    sys.exit(0 if res["ok"] else 1)
